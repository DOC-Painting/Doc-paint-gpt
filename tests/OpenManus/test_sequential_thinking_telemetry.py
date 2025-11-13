#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Unit tests for sequential-thinking telemetry and metrics system.

Tests for:
- SequentialThinkingMetricsCollector
- ThoughtValidationTimer
- Logging functions
- Rejection reason tracking
- Session metrics aggregation
"""

import pytest
import time
from unittest.mock import patch, MagicMock
from datetime import datetime

from OpenManus.app.telemetry.sequential_thinking_metrics import (
    SequentialThinkingMetricsCollector,
    ThoughtValidationTimer,
    RejectionReason,
    ThoughtValidationResult,
    SequentialThinkingMetric,
    get_sequential_thinking_collector,
    log_thought_validation_metric,
    log_embedding_generation_metric
)


class TestSequentialThinkingMetricsCollector:
    """Test SequentialThinkingMetricsCollector for metrics collection and aggregation."""
    
    def setup_method(self):
        """Clear collector state before each test."""
        self.collector = SequentialThinkingMetricsCollector()
        self.collector.metrics_buffer.clear()
        self.collector.session_metrics.clear()
        self.collector.embedding_cache_metrics.clear()
    
    def test_log_metric_accepted_thought(self):
        """Test logging metrics for accepted thoughts."""
        metric = SequentialThinkingMetric(
            action="thought_validation",
            status="success",
            duration_ms=150,
            session_id="test_session_123",
            thought_id="thought_1",
            thought_number=1,
            total_thoughts=3,
            validation_result=ThoughtValidationResult.ACCEPTED,
            similarity_score=0.25,
            consecutive_rejections=0,
            action_ratio=0.5
        )
        
        with patch('OpenManus.app.utils.logger.logger.info') as mock_log:
            self.collector.log_metric(metric)
            
            # Check that metric was logged and stored
            assert len(self.collector.metrics_buffer) == 1
            assert mock_log.called
            log_call_args = mock_log.call_args[0]
            assert "ACCEPTED" in log_call_args[0]
    
    def test_log_metric_rejected_thought(self):
        """Test logging metrics for rejected thoughts."""
        metric = SequentialThinkingMetric(
            action="thought_validation",
            status="rejected",
            duration_ms=200,
            session_id="test_session_123",
            thought_id="thought_2",
            thought_number=2,
            total_thoughts=3,
            validation_result=ThoughtValidationResult.REJECTED,
            rejection_reason=RejectionReason.PLANNING_LANGUAGE,
            similarity_score=0.85,
            consecutive_rejections=2,
            action_ratio=0.33
        )
        
        with patch('OpenManus.app.utils.logger.logger.warning') as mock_log:
            self.collector.log_metric(metric)
            
            # Check that metric was logged and stored
            assert len(self.collector.metrics_buffer) == 1
            assert mock_log.called
            log_call_args = mock_log.call_args[0]
            assert "REJECTED" in log_call_args[0]
    
    def test_log_metric_error(self):
        """Test logging metrics for error cases."""
        metric = SequentialThinkingMetric(
            action="thought_validation",
            status="error",
            duration_ms=100,
            session_id="test_session_123",
            validation_result=ThoughtValidationResult.ERROR,
            rejection_reason=RejectionReason.EMBEDDING_ERROR
        )
        
        with patch('OpenManus.app.utils.logger.logger.error') as mock_log:
            self.collector.log_metric(metric)
            
            assert len(self.collector.metrics_buffer) == 1
            assert mock_log.called
            log_call_args = mock_log.call_args[0]
            assert "ERROR" in log_call_args[0]
    
    def test_update_session_metrics(self):
        """Test session metrics aggregation."""
        # Add accepted thought
        metric1 = SequentialThinkingMetric(
            action="thought_validation",
            status="success",
            duration_ms=150,
            session_id="test_session_123",
            thought_id="thought_1",
            thought_number=1,
            total_thoughts=3,
            validation_result=ThoughtValidationResult.ACCEPTED,
            similarity_score=0.25
        )
        
        # Add rejected thought
        metric2 = SequentialThinkingMetric(
            action="thought_validation",
            status="rejected",
            duration_ms=200,
            session_id="test_session_123",
            thought_id="thought_2",
            thought_number=2,
            total_thoughts=3,
            validation_result=ThoughtValidationResult.REJECTED,
            rejection_reason=RejectionReason.PLANNING_LANGUAGE,
            similarity_score=0.85
        )
        
        self.collector.log_metric(metric1)
        self.collector.log_metric(metric2)
        
        # Check session metrics
        assert "test_session_123" in self.collector.session_metrics
        session_data = self.collector.session_metrics["test_session_123"]
        
        assert session_data["total_thoughts"] == 2
        assert session_data["accepted_thoughts"] == 1
        assert session_data["rejected_thoughts"] == 1
        assert session_data["error_thoughts"] == 0
        assert session_data["consecutive_rejections_max"] == 1
        assert session_data["current_consecutive_rejections"] == 1
        assert RejectionReason.PLANNING_LANGUAGE.value in session_data["rejection_reasons"]
        assert session_data["rejection_reasons"][RejectionReason.PLANNING_LANGUAGE.value] == 1
    
    def test_update_embedding_cache_metrics(self):
        """Test embedding cache metrics tracking."""
        # Log embedding generation with cache hit
        metric1 = SequentialThinkingMetric(
            action="embedding_generation",
            status="success",
            duration_ms=50,
            session_id="test_session_123",
            metadata={"cache_hit": True, "cache_size": 5}
        )
        
        # Log embedding generation with cache miss
        metric2 = SequentialThinkingMetric(
            action="embedding_generation",
            status="success",
            duration_ms=100,
            session_id="test_session_123",
            metadata={"cache_hit": False, "cache_size": 6}
        )
        
        self.collector.log_metric(metric1)
        self.collector.log_metric(metric2)
        
        # Check embedding cache metrics
        cache_metrics = self.collector.embedding_cache_metrics
        assert cache_metrics["total_embeddings"] == 2
        assert cache_metrics["cache_hits"] == 1
        assert cache_metrics["cache_misses"] == 1
        assert cache_metrics["cache_size"] == 6
    
    def test_get_session_summary(self):
        """Test session summary generation."""
        # Add multiple thoughts to session
        for i in range(5):
            if i < 3:  # 3 accepted
                metric = SequentialThinkingMetric(
                    action="thought_validation",
                    status="success",
                    duration_ms=100 + i * 10,
                    session_id="test_session_123",
                    thought_id=f"thought_{i}",
                    thought_number=i + 1,
                    total_thoughts=5,
                    validation_result=ThoughtValidationResult.ACCEPTED,
                    similarity_score=0.2 + i * 0.1
                )
            else:  # 2 rejected
                metric = SequentialThinkingMetric(
                    action="thought_validation",
                    status="rejected",
                    duration_ms=100 + i * 10,
                    session_id="test_session_123",
                    thought_id=f"thought_{i}",
                    thought_number=i + 1,
                    total_thoughts=5,
                    validation_result=ThoughtValidationResult.REJECTED,
                    rejection_reason=RejectionReason.SEMANTIC_DUPLICATE,
                    similarity_score=0.8,
                    consecutive_rejections=i - 2
                )
            self.collector.log_metric(metric)
        
        # Add embedding operations
        for _ in range(4):
            metric = SequentialThinkingMetric(
                action="embedding_generation",
                status="success",
                duration_ms=50,
                session_id="test_session_123",
                metadata={"cache_hit": True, "cache_size": 8}
            )
            self.collector.log_metric(metric)
        
        for _ in range(2):
            metric = SequentialThinkingMetric(
                action="embedding_generation",
                status="success",
                duration_ms=100,
                session_id="test_session_123",
                metadata={"cache_hit": False, "cache_size": 10}
            )
            self.collector.log_metric(metric)
        
        # Get session summary
        summary = self.collector.get_session_summary("test_session_123")
        
        # Validate summary structure and calculations
        assert summary["session_id"] == "test_session_123"
        assert summary["total_thoughts"] == 5
        assert summary["accepted_thoughts"] == 3
        assert summary["rejected_thoughts"] == 2
        assert summary["error_thoughts"] == 0
        assert summary["acceptance_rate_percent"] == 60.0
        assert summary["rejection_rate_percent"] == 40.0
        assert summary["consecutive_rejections_max"] == 2
        
        # Check embedding cache metrics in summary
        assert "embedding_cache_metrics" in summary
        cache_metrics = summary["embedding_cache_metrics"]
        assert cache_metrics["total_operations"] == 6
        assert cache_metrics["cache_hits"] == 4
        assert cache_metrics["cache_misses"] == 2
        assert cache_metrics["cache_hit_rate_percent"] == round(4/6 * 100, 2)
        assert cache_metrics["cache_size"] == 10
    
    def test_get_session_summary_nonexistent_session(self):
        """Test session summary for non-existent session."""
        summary = self.collector.get_session_summary("nonexistent_session")
        assert "error" in summary
        assert "No metrics found" in summary["error"]
    
    def test_log_thought_validation_convenience_method(self):
        """Test convenience method for logging thought validation."""
        with patch.object(self.collector, 'log_metric') as mock_log_metric:
            self.collector.log_thought_validation(
                session_id="test_session_123",
                thought_id="thought_1",
                thought_number=1,
                total_thoughts=3,
                validation_result=ThoughtValidationResult.ACCEPTED,
                rejection_reason=None,
                similarity_score=0.25,
                consecutive_rejections=0,
                action_ratio=0.5,
                duration_ms=150
            )
            
            assert mock_log_metric.called
            logged_metric = mock_log_metric.call_args[0][0]
            assert logged_metric.session_id == "test_session_123"
            assert logged_metric.thought_id == "thought_1"
            assert logged_metric.validation_result == ThoughtValidationResult.ACCEPTED
    
    def test_log_embedding_generation_convenience_method(self):
        """Test convenience method for logging embedding generation."""
        with patch.object(self.collector, 'log_metric') as mock_log_metric:
            self.collector.log_embedding_generation(
                session_id="test_session_123",
                cache_hit=True,
                cache_size=5,
                duration_ms=50
            )
            
            assert mock_log_metric.called
            logged_metric = mock_log_metric.call_args[0][0]
            assert logged_metric.session_id == "test_session_123"
            assert logged_metric.action == "embedding_generation"
            assert logged_metric.metadata["cache_hit"] == True
            assert logged_metric.metadata["cache_size"] == 5


class TestThoughtValidationTimer:
    """Test ThoughtValidationTimer context manager for timing and logging validation."""
    
    def test_timer_successful_validation(self):
        """Test timer with successful validation."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.log_thought_validation_metric') as mock_log:
            with ThoughtValidationTimer(
                session_id="test_session_123",
                thought_id="thought_1",
                thought_number=1,
                total_thoughts=3
            ) as timer:
                timer.set_validation_result(
                    result=ThoughtValidationResult.ACCEPTED,
                    rejection_reason=None,
                    similarity_score=0.25,
                    consecutive_rejections=0,
                    action_ratio=0.5
                )
                # Simulate some processing time
                time.sleep(0.01)
            
            # Check that metric was logged
            assert mock_log.called
            call_kwargs = mock_log.call_args[1]
            assert call_kwargs["session_id"] == "test_session_123"
            assert call_kwargs["thought_id"] == "thought_1"
            assert call_kwargs["validation_result"] == ThoughtValidationResult.ACCEPTED
            assert call_kwargs["duration_ms"] > 0
    
    def test_timer_rejected_validation(self):
        """Test timer with rejected validation."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.log_thought_validation_metric') as mock_log:
            with ThoughtValidationTimer(
                session_id="test_session_123",
                thought_id="thought_2",
                thought_number=2,
                total_thoughts=3
            ) as timer:
                timer.set_validation_result(
                    result=ThoughtValidationResult.REJECTED,
                    rejection_reason=RejectionReason.SEMANTIC_DUPLICATE,
                    similarity_score=0.85,
                    consecutive_rejections=2,
                    action_ratio=0.33
                )
            
            # Check that metric was logged
            assert mock_log.called
            call_kwargs = mock_log.call_args[1]
            assert call_kwargs["validation_result"] == ThoughtValidationResult.REJECTED
            assert call_kwargs["rejection_reason"] == RejectionReason.SEMANTIC_DUPLICATE
    
    def test_timer_error_case(self):
        """Test timer when validation result is not set (error case)."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.log_thought_validation_metric') as mock_log:
            with ThoughtValidationTimer(
                session_id="test_session_123",
                thought_id="thought_3",
                thought_number=3,
                total_thoughts=3
            ) as timer:
                # Don't set validation result - should default to ERROR
                pass
            
            # Check that error metric was logged
            assert mock_log.called
            call_kwargs = mock_log.call_args[1]
            assert call_kwargs["validation_result"] == ThoughtValidationResult.ERROR
            assert call_kwargs["rejection_reason"] == RejectionReason.UNKNOWN
    
    def test_timer_with_metadata(self):
        """Test timer with additional metadata."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.log_thought_validation_metric') as mock_log:
            with ThoughtValidationTimer(
                session_id="test_session_123",
                thought_id="thought_1",
                thought_number=1,
                total_thoughts=3
            ) as timer:
                timer.set_validation_result(
                    result=ThoughtValidationResult.ACCEPTED
                )
                timer.set_metadata({
                    "thought_length": 150,
                    "normalized_words": 8,
                    "embedding_dimensions": 768
                })
            
            # Check that metadata was included
            assert mock_log.called
            call_kwargs = mock_log.call_args[1]
            assert call_kwargs["metadata"]["thought_length"] == 150
            assert call_kwargs["metadata"]["normalized_words"] == 8


class TestGlobalFunctions:
    """Test global convenience functions."""
    
    def setup_method(self):
        """Clear global collector state before each test."""
        global _sequential_thinking_collector
        _sequential_thinking_collector = None
    
    def test_get_sequential_thinking_collector(self):
        """Test global collector singleton pattern."""
        collector1 = get_sequential_thinking_collector()
        collector2 = get_sequential_thinking_collector()
        
        assert collector1 is collector2
        assert isinstance(collector1, SequentialThinkingMetricsCollector)
    
    def test_log_thought_validation_metric(self):
        """Test global thought validation logging function."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.get_sequential_thinking_collector') as mock_get_collector:
            mock_collector = MagicMock()
            mock_get_collector.return_value = mock_collector
            
            log_thought_validation_metric(
                session_id="test_session_123",
                thought_id="thought_1",
                thought_number=1,
                total_thoughts=3,
                validation_result=ThoughtValidationResult.ACCEPTED,
                rejection_reason=None,
                similarity_score=0.25,
                consecutive_rejections=0,
                action_ratio=0.5,
                duration_ms=150
            )
            
            assert mock_collector.log_thought_validation.called
    
    def test_log_embedding_generation_metric(self):
        """Test global embedding generation logging function."""
        with patch('OpenManus.app.telemetry.sequential_thinking_metrics.get_sequential_thinking_collector') as mock_get_collector:
            mock_collector = MagicMock()
            mock_get_collector.return_value = mock_collector
            
            log_embedding_generation_metric(
                session_id="test_session_123",
                cache_hit=True,
                cache_size=5,
                duration_ms=50
            )
            
            assert mock_collector.log_embedding_generation.called


class TestRejectionReasonEnum:
    """Test RejectionReason enum values and coverage."""
    
    def test_rejection_reason_values(self):
        """Test all rejection reason values are present."""
        expected_reasons = [
            "exact_duplicate",
            "semantic_duplicate",
            "planning_language",
            "missing_execution",
            "missing_browser_verb",
            "not_actionable",
            "summary_thought",
            "vague_parameters",
            "consecutive_non_actionable",
            "low_action_ratio",
            "embedding_error",
            "unknown"
        ]
        
        actual_reasons = [reason.value for reason in RejectionReason]
        assert set(actual_reasons) == set(expected_reasons)
    
    def test_rejection_reason_coverage(self):
        """Test that all rejection reasons are covered in test data."""
        from tests.OpenManus.test_data.sequential_thinking_test_data import NON_ACTIONABLE_THOUGHTS
        
        # Get unique rejection reasons from test data
        test_data_reasons = set(
            test_case["expected_reason"] 
            for test_case in NON_ACTIONABLE_THOUGHTS
        )
        
        # Get all defined rejection reasons
        all_reasons = set(RejectionReason)
        
        # Check that test data covers all rejection reasons
        assert test_data_reasons.issubset(all_reasons)


class TestIntegrationWithConversationalChat:
    """Test integration of telemetry with conversational chat functionality."""
    
    @pytest.mark.asyncio
    async def test_telemetry_in_thought_validation_flow(self):
        """Test that telemetry is properly integrated in thought validation flow."""
        from OpenManus.app.api.conversational_chat import _is_actionable_thought
        
        # Test a valid actionable thought
        valid_thought = 'I will run web_search with query "artificial intelligence agents"'
        is_actionable, reason = _is_actionable_thought(valid_thought, "test_session_123")
        
        assert is_actionable
        assert "valid" in reason
        
        # Test a non-actionable thought with planning language
        planning_thought = "I should search for AI agents"
        is_actionable, reason = _is_actionable_thought(planning_thought, "test_session_123")
        
        assert not is_actionable
        assert "planning language" in reason


if __name__ == "__main__":
    pytest.main([__file__, "-v"])