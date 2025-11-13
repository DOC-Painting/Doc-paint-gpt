"""
Tests for Curiosity Controller - Comprehensive test suite for all phases
Tests gap identification, prioritization, investigation, and resolution
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from app.curiosity_controller import CuriosityController
from app.cypher_validator import CypherValidator
from app.curiosity_metrics import CuriosityMetrics


class TestCuriosityController:
    """Test suite for CuriosityController"""
    
    @pytest.fixture
    def mock_graphiti(self):
        """Mock Graphiti client"""
        mock = AsyncMock()
        mock.run_cypher = AsyncMock()
        return mock
    
    @pytest.fixture
    def curiosity(self, mock_graphiti):
        """CuriosityController with mocked Graphiti"""
        controller = CuriosityController(graphiti_client=mock_graphiti)
        return controller
    
    @pytest.fixture
    def validator(self):
        """CypherValidator instance"""
        return CypherValidator()
    
    @pytest.mark.asyncio
    async def test_ensure_task_context_with_active_task(self, curiosity, mock_graphiti):
        """Test ensure_task_context when active task exists"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{'task_id': '123'}]
        
        # Act
        task_id = await curiosity.ensure_task_context()
        
        # Assert
        assert task_id == '123'
        mock_graphiti.run_cypher.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_ensure_task_context_creates_self_reflection(self, curiosity, mock_graphiti):
        """Test ensure_task_context creates Self-Reflection task when no active task"""
        # Arrange
        mock_graphiti.run_cypher.side_effect = [
            [],  # No active task
            [{'task_id': '456'}]  # Created task
        ]
        
        # Act
        task_id = await curiosity.ensure_task_context()
        
        # Assert
        assert task_id == '456'
        assert mock_graphiti.run_cypher.call_count == 2
    
    @pytest.mark.asyncio
    async def test_identify_gap_active_trigger(self, curiosity, mock_graphiti):
        """Test Phase 1: Active gap identification"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'gap_id': 'gap-789',
            'topic': 'webpack',
            'status': 'Pending Investigation'
        }]
        
        # Act
        result = await curiosity.identify_gap(
            topic='webpack',
            task_id='task-123',
            source_drive='Curiosity',
            priority=5
        )
        
        # Assert
        assert result['gap_id'] == 'gap-789'
        assert result['topic'] == 'webpack'
        assert result['status'] == 'Pending Investigation'
        
        # Verify Cypher was called with correct parameters
        call_args = mock_graphiti.run_cypher.call_args
        assert 'webpack' in str(call_args)
        assert 'Curiosity' in str(call_args)
        assert '5' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_identify_gap_creates_self_reflection_task(self, curiosity, mock_graphiti):
        """Test gap identification creates Self-Reflection task when needed"""
        # Arrange
        mock_graphiti.run_cypher.side_effect = [
            [],  # No active task
            [{'task_id': 'self-reflect-123'}],  # Created task
            [{'gap_id': 'gap-456', 'topic': 'npm', 'status': 'Pending Investigation'}]
        ]
        
        # Act
        result = await curiosity.identify_gap(topic='npm')
        
        # Assert
        assert result['gap_id'] == 'gap-456'
        assert mock_graphiti.run_cypher.call_count == 3
    
    @pytest.mark.asyncio
    async def test_prioritize_gaps(self, curiosity, mock_graphiti):
        """Test Phase 2: Gap prioritization"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [
            {'gap_id': 'gap-1', 'topic': 'npm command', 'total_priority': 25, 'status': 'Pending Investigation'},
            {'gap_id': 'gap-2', 'topic': 'webpack', 'total_priority': 15, 'status': 'Pending Investigation'}
        ]
        
        # Act
        gaps = await curiosity.prioritize_gaps(limit=2)
        
        # Assert
        assert len(gaps) == 2
        assert gaps[0]['topic'] == 'npm command'
        assert gaps[0]['total_priority'] == 25
        assert gaps[1]['topic'] == 'webpack'
        assert gaps[1]['total_priority'] == 15
        
        # Verify priority boosting logic
        call_args = mock_graphiti.run_cypher.call_args
        assert 'failure_boost' in str(call_args)
        assert 'user_boost' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_create_investigation_task(self, curiosity, mock_graphiti):
        """Test Phase 3: Investigation task creation"""
        # Arrange
        mock_graphiti.run_cypher.side_effect = [
            [{'topic': 'npm command'}],  # Get gap details
            [{
                'task_id': 'task-456',
                'plan_id': 'plan-789',
                'step_id': 'step-101',
                'task_name': 'Investigate: npm command'
            }]
        ]
        
        # Act
        result = await curiosity.create_investigation_task(gap_id='gap-123')
        
        # Assert
        assert result['task_id'] == 'task-456'
        assert result['plan_id'] == 'plan-789'
        assert result['step_id'] == 'step-101'
        assert result['task_name'] == 'Investigate: npm command'
        
        # Verify gap status was updated
        call_args = mock_graphiti.run_cypher.call_args_list[-1]
        assert 'Under Investigation' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_resolve_gap(self, curiosity, mock_graphiti):
        """Test Phase 4: Knowledge resolution and gap closure"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'knowledge_id': 'knowledge-999',
            'topic': 'npm',
            'content': 'NPM is the Node Package Manager',
            'source': 'npm --help'
        }]
        
        # Act
        result = await curiosity.resolve_gap(
            gap_id='gap-123',
            knowledge_content='NPM is the Node Package Manager',
            source_action_id='action-456'
        )
        
        # Assert
        assert result['knowledge_id'] == 'knowledge-999'
        assert result['topic'] == 'npm'
        assert result['content'] == 'NPM is the Node Package Manager'
        assert result['source'] == 'npm --help'
        
        # Verify gap was marked as resolved
        call_args = mock_graphiti.run_cypher.call_args
        assert 'Resolved' in str(call_args)
        assert 'resolved_at' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_boredom_trigger_with_gaps(self, curiosity, mock_graphiti):
        """Test boredom trigger finds and returns gaps"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'gap_id': 'gap-789',
            'topic': 'webpack',
            'total_priority': 20,
            'status': 'Pending Investigation'
        }]
        
        # Act
        result = await curiosity.boredom_trigger()
        
        # Assert
        assert result is not None
        assert result['topic'] == 'webpack'
        assert result['total_priority'] == 20
        assert curiosity._metrics['boredom_triggers'] == 1
    
    @pytest.mark.asyncio
    async def test_boredom_trigger_no_gaps(self, curiosity, mock_graphiti):
        """Test boredom trigger returns None when no gaps found"""
        # Arrange
        mock_graphiti.run_cypher.return_value = []
        
        # Act
        result = await curiosity.boredom_trigger()
        
        # Assert
        assert result is None
    
    @pytest.mark.asyncio
    async def test_watchdog_check_strategy_less_actions(self, curiosity, mock_graphiti):
        """Test watchdog detects actions without strategies"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{'unstrategized_count': 3}]
        
        # Act
        await curiosity._check_strategy_less_actions()
        
        # Assert
        assert curiosity._metrics['gaps_discovered'] == 1
        call_args = mock_graphiti.run_cypher.call_args
        assert 'Decision-making frameworks' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_watchdog_check_unresolved_failures(self, curiosity, mock_graphiti):
        """Test watchdog detects unresolved failures"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{'unresolved_failures': 2}]
        
        # Act
        await curiosity._check_unresolved_failures()
        
        # Assert
        assert curiosity._metrics['gaps_discovered'] == 1
        call_args = mock_graphiti.run_cypher.call_args
        assert 'Failure analysis' in str(call_args)
    
    def test_get_metrics(self, curiosity):
        """Test metrics retrieval"""
        # Act
        metrics = curiosity.get_metrics()
        
        # Assert
        assert 'gaps_discovered' in metrics
        assert 'gaps_resolved' in metrics
        assert 'average_resolution_time' in metrics
    
    def test_cypher_validator_node_properties(self, validator):
        """Test CypherValidator node property validation"""
        # Test valid node
        is_valid, errors = validator.validate_node_data('KnowledgeGap', {
            'topic': 'npm',
            'source_drive': 'Curiosity',
            'status': 'Pending Investigation',
            'created_at': 1234567890,
            'timestamp_discovered': 1234567890,
            'priority': 5,
            'resolved_at': None
        })
        
        assert is_valid
        assert len(errors) == 0
    
    def test_cypher_validator_node_properties_invalid(self, validator):
        """Test CypherValidator catches invalid node data"""
        # Test invalid priority
        is_valid, errors = validator.validate_node_data('KnowledgeGap', {
            'topic': 'npm',
            'source_drive': 'Curiosity',
            'status': 'Pending Investigation',
            'created_at': 1234567890,
            'timestamp_discovered': 1234567890,
            'priority': 15,  # Invalid: > 10
            'resolved_at': None
        })
        
        assert not is_valid
        assert any('priority' in error for error in errors)
    
    def test_cypher_validator_temporal_nodes(self, validator):
        """Test CypherValidator temporal node validation"""
        # Test Action without timestamp
        is_valid, errors = validator.validate_node_data('Action', {
            'name': 'terminal.execute',
            'target': 'npm',
            'command': 'npm --help'
            # Missing timestamp
        })
        
        assert not is_valid
        assert any('timestamp' in error for error in errors)
    
    def test_cypher_validator_unknown_node_type(self, validator):
        """Test CypherValidator handles unknown node types"""
        is_valid, errors = validator.validate_node_data('UnknownNode', {
            'some_prop': 'value'
        })
        
        assert not is_valid
        assert any('Unknown node type' in error for error in errors)


class TestCuriosityMetrics:
    """Test suite for CuriosityMetrics"""
    
    @pytest.fixture
    def metrics(self):
        """CuriosityMetrics instance"""
        return CuriosityMetrics()
    
    @pytest.mark.asyncio
    async def test_record_gap_discovered(self, metrics):
        """Test recording gap discovery"""
        # Act
        await metrics.record_gap_discovered('gap-123', 'npm', 'Curiosity', 5)
        
        # Assert
        assert 'gap-123' in metrics.gaps
        gap = metrics.gaps['gap-123']
        assert gap.topic == 'npm'
        assert gap.source_drive == 'Curiosity'
        assert gap.priority == 5
        assert gap.resolved_at is None
    
    @pytest.mark.asyncio
    async def test_record_gap_resolved(self, metrics):
        """Test recording gap resolution"""
        # Arrange
        await metrics.record_gap_discovered('gap-123', 'npm')
        await asyncio.sleep(0.1)  # Small delay to ensure time difference
        
        # Act
        await metrics.record_gap_resolved('gap-123')
        
        # Assert
        gap = metrics.gaps['gap-123']
        assert gap.resolved_at is not None
        assert gap.resolution_time is not None
        assert gap.resolution_time > 0
    
    @pytest.mark.asyncio
    async def test_get_current_metrics(self, metrics):
        """Test getting current metrics snapshot"""
        # Arrange
        await metrics.record_gap_discovered('gap-1', 'npm')
        await metrics.record_gap_discovered('gap-2', 'webpack')
        await metrics.record_gap_resolved('gap-1')
        
        # Act
        snapshot = await metrics.get_current_metrics()
        
        # Assert
        assert snapshot.gaps_discovered == 2
        assert snapshot.gaps_resolved == 1
        assert snapshot.active_gaps == 1
        assert 'npm' in snapshot.gap_topics
        assert 'webpack' in snapshot.gap_topics
    
    @pytest.mark.asyncio
    async def test_get_trending_topics(self, metrics):
        """Test trending topics calculation"""
        # Arrange
        await metrics.record_gap_discovered('gap-1', 'npm')
        await metrics.record_gap_discovered('gap-2', 'npm')
        await metrics.record_gap_discovered('gap-3', 'webpack')
        
        # Act
        trending = await metrics.get_trending_topics(hours=1)
        
        # Assert
        assert len(trending) == 2
        assert trending[0] == ('npm', 2)  # Most frequent
        assert trending[1] == ('webpack', 1)
    
    @pytest.mark.asyncio
    async def test_get_resolution_rate(self, metrics):
        """Test resolution rate calculation"""
        # Arrange
        await metrics.record_gap_discovered('gap-1', 'npm')
        await metrics.record_gap_discovered('gap-2', 'webpack')
        await metrics.record_gap_resolved('gap-1')
        
        # Act
        rate = await metrics.get_resolution_rate(hours=1)
        
        # Assert
        assert rate == 50.0  # 1 out of 2 resolved
    
    @pytest.mark.asyncio
    async def test_get_learning_velocity(self, metrics):
        """Test learning velocity calculation"""
        # Arrange
        await metrics.record_gap_discovered('gap-1', 'npm')
        await metrics.record_gap_discovered('gap-2', 'webpack')
        await metrics.record_gap_resolved('gap-1')
        await metrics.record_gap_resolved('gap-2')
        
        # Act
        velocity = await metrics.get_learning_velocity(hours=1)
        
        # Assert
        assert velocity == 2.0  # 2 gaps resolved per hour
    
    @pytest.mark.asyncio
    async def test_generate_dashboard(self, metrics):
        """Test dashboard generation"""
        # Arrange
        await metrics.record_gap_discovered('gap-1', 'npm', priority=8)
        await metrics.record_gap_discovered('gap-2', 'webpack', priority=3)
        await metrics.record_gap_resolved('gap-1')
        
        # Act
        dashboard = await metrics.generate_dashboard()
        
        # Assert
        assert 'summary' in dashboard
        assert 'trends' in dashboard
        assert 'topics' in dashboard
        assert 'performance' in dashboard
        assert 'alerts' in dashboard
        
        summary = dashboard['summary']
        assert summary['gaps_discovered'] == 2
        assert summary['gaps_resolved'] == 1
        assert summary['active_gaps'] == 1
        
        topics = dashboard['topics']
        assert len(topics['trending']) == 2
        assert len(topics['distribution']) == 2
    
    @pytest.mark.asyncio
    async def test_alerts_high_active_gaps(self, metrics):
        """Test alert generation for high active gaps"""
        # Arrange: Create many unresolved gaps
        for i in range(12):
            await metrics.record_gap_discovered(f'gap-{i}', f'topic-{i}')
        
        # Act
        dashboard = await metrics.generate_dashboard()
        alerts = dashboard['alerts']
        
        # Assert
        warning_alerts = [a for a in alerts if a['level'] == 'warning']
        gap_alerts = [a for a in warning_alerts if a['type'] == 'active_gaps_high']
        assert len(gap_alerts) == 1
        assert '12' in gap_alerts[0]['message']
    
    @pytest.mark.asyncio
    async def test_alerts_low_resolution_rate(self, metrics):
        """Test alert generation for low resolution rate"""
        # Arrange: Create gaps but resolve few
        for i in range(5):
            await metrics.record_gap_discovered(f'gap-{i}', f'topic-{i}')
        await metrics.record_gap_resolved('gap-0')  # Only resolve 1
        
        # Act
        dashboard = await metrics.generate_dashboard()
        alerts = dashboard['alerts']
        
        # Assert
        warning_alerts = [a for a in alerts if a['level'] == 'warning']
        rate_alerts = [a for a in warning_alerts if a['type'] == 'low_resolution_rate']
        assert len(rate_alerts) == 1
        assert '20.0%' in rate_alerts[0]['message']  # 1 out of 5 = 20%
    
    @pytest.mark.asyncio
    async def test_alerts_learning_streak(self, metrics):
        """Test alert generation for learning streak"""
        # Arrange: Resolve multiple gaps quickly
        for i in range(4):
            await metrics.record_gap_discovered(f'gap-{i}', f'topic-{i}')
            await asyncio.sleep(0.01)  # Small delay
            await metrics.record_gap_resolved(f'gap-{i}')
        
        # Act
        dashboard = await metrics.generate_dashboard()
        alerts = dashboard['alerts']
        
        # Assert
        success_alerts = [a for a in alerts if a['level'] == 'success']
        streak_alerts = [a for a in success_alerts if a['type'] == 'learning_streak']
        assert len(streak_alerts) == 1
        assert '4' in streak_alerts[0]['message']


# Integration test for full curiosity cycle
@pytest.mark.asyncio
async def test_full_curiosity_cycle():
    """Test complete curiosity cycle: gap → prioritize → investigate → resolve"""
    # Arrange
    mock_graphiti = AsyncMock()
    curiosity = CuriosityController(graphiti_client=mock_graphiti)
    
    # Mock the Cypher responses for each phase
    mock_graphiti.run_cypher.side_effect = [
        # Phase 1: identify_gap
        [{'gap_id': 'gap-123', 'topic': 'npm', 'status': 'Pending Investigation'}],
        # Phase 2: prioritize_gaps
        [{'gap_id': 'gap-123', 'topic': 'npm', 'total_priority': 20, 'status': 'Pending Investigation'}],
        # Phase 3: create_investigation_task (get gap details)
        [{'topic': 'npm'}],
        # Phase 3: create_investigation_task (create task/plan/step)
        [{
            'task_id': 'task-456',
            'plan_id': 'plan-789',
            'step_id': 'step-101',
            'task_name': 'Investigate: npm'
        }],
        # Phase 4: resolve_gap
        [{
            'knowledge_id': 'knowledge-999',
            'topic': 'npm',
            'content': 'NPM is the Node Package Manager',
            'source': 'npm --help'
        }]
    ]
    
    # Act - Full cycle
    # Phase 1: Identify gap
    gap = await curiosity.identify_gap(topic='npm')
    assert gap['topic'] == 'npm'
    
    # Phase 2: Prioritize
    gaps = await curiosity.prioritize_gaps()
    assert len(gaps) == 1
    assert gaps[0]['topic'] == 'npm'
    
    # Phase 3: Create investigation
    investigation = await curiosity.create_investigation_task(gap['gap_id'])
    assert investigation['task_name'] == 'Investigate: npm'
    
    # Phase 4: Resolve gap
    knowledge = await curiosity.resolve_gap(
        gap_id=gap['gap_id'],
        knowledge_content='NPM is the Node Package Manager'
    )
    assert knowledge['topic'] == 'npm'
    
    # Assert - Verify all phases were called
    assert mock_graphiti.run_cypher.call_count == 5
    
    # Assert - Verify metrics
    metrics = curiosity.get_metrics()
    assert metrics['gaps_discovered'] == 1
    assert metrics['gaps_resolved'] == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])