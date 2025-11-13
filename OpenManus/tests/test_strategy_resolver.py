"""
Tests for Strategy Resolver - Tests strategy resolution, baseline creation, and evolution
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from app.strategy_resolver import StrategyResolver


class TestStrategyResolver:
    """Test suite for StrategyResolver"""
    
    @pytest.fixture
    def mock_graphiti(self):
        """Mock Graphiti client"""
        mock = AsyncMock()
        mock.run_cypher = AsyncMock()
        return mock
    
    @pytest.fixture
    def mock_curiosity(self, mock_graphiti):
        """Mock CuriosityController"""
        mock = AsyncMock()
        mock.graphiti = mock_graphiti
        mock.identify_gap = AsyncMock()
        return mock
    
    @pytest.fixture
    def resolver(self, mock_curiosity):
        """StrategyResolver with mocked dependencies"""
        with patch('app.strategy_resolver.get_curiosity_controller', return_value=mock_curiosity):
            resolver = StrategyResolver()
            return resolver
    
    def test_extract_core_verb_browser_click(self, resolver):
        """Test core verb extraction from browser.click"""
        verb = resolver._extract_core_verb("browser.click(element)")
        assert verb == "click"
    
    def test_extract_core_verb_terminal_execute(self, resolver):
        """Test core verb extraction from terminal.execute"""
        verb = resolver._extract_core_verb("terminal.execute('npm --help')")
        assert verb == "execute"
    
    def test_extract_core_verb_research_search(self, resolver):
        """Test core verb extraction from research.web_search"""
        verb = resolver._extract_core_verb("research.web_search('webpack')")
        assert verb == "web_search"
    
    def test_extract_core_verb_no_parameters(self, resolver):
        """Test core verb extraction without parameters"""
        verb = resolver._extract_core_verb("simple_action")
        assert verb == "simple_action"
    
    @pytest.mark.asyncio
    async def test_find_best_strategy_found(self, resolver, mock_graphiti):
        """Test finding an existing strategy"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'name': 'Check for disabled properties, then click',
            'priority': 10
        }]
        
        # Act
        strategy = await resolver._find_best_strategy("click")
        
        # Assert
        assert strategy is not None
        assert strategy['name'] == 'Check for disabled properties, then click'
        assert strategy['priority'] == 10
        
        # Verify Cypher query
        call_args = mock_graphiti.run_cypher.call_args
        assert 'click' in str(call_args)
        assert 'CONTAINS' in str(call_args)
        assert 'OVERRIDES' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_find_best_strategy_not_found(self, resolver, mock_graphiti):
        """Test when no strategy is found"""
        # Arrange
        mock_graphiti.run_cypher.return_value = []
        
        # Act
        strategy = await resolver._find_best_strategy("unknown_verb")
        
        # Assert
        assert strategy is None
    
    @pytest.mark.asyncio
    async def test_create_baseline_strategy(self, resolver, mock_curiosity, mock_graphiti):
        """Test baseline strategy creation with gap"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'strategy_id': '123',
            'name': 'Baseline strategy for test_action'
        }]
        
        mock_curiosity.identify_gap.return_value = {
            'gap_id': 'gap-456',
            'topic': 'Best practices for test_action actions'
        }
        
        # Act
        baseline_name, gap_id = await resolver._create_baseline_strategy("test_action")
        
        # Assert
        assert baseline_name == 'Baseline strategy for test_action'
        assert gap_id == 'gap-456'
        
        # Verify strategy creation
        strategy_call = mock_graphiti.run_cypher.call_args_list[0]
        assert 'Baseline strategy for test_action' in str(strategy_call)
        assert 'priority: 1' in str(strategy_call)
        assert 'is_baseline: true' in str(strategy_call)
        
        # Verify gap creation
        mock_curiosity.identify_gap.assert_called_once_with(
            topic='Best practices for test_action actions',
            source_drive='Meta-cognition',
            priority=6
        )
        
        # Verify NEEDS_INVESTIGATION relationship
        rel_call = mock_graphiti.run_cypher.call_args_list[1]
        assert 'NEEDS_INVESTIGATION' in str(rel_call)
        assert '123' in str(rel_call)
        assert 'gap-456' in str(rel_call)
    
    @pytest.mark.asyncio
    async def test_resolve_strategy_found(self, resolver, mock_graphiti):
        """Test resolving a strategy that exists"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'name': 'Existing strategy',
            'priority': 5
        }]
        
        # Act
        strategy_name, gap_id = await resolver.resolve_strategy(
            "browser.click(element)",
            {}
        )
        
        # Assert
        assert strategy_name == 'Existing strategy'
        assert gap_id is None
    
    @pytest.mark.asyncio
    async def test_resolve_strategy_not_found(self, resolver, mock_graphiti, mock_curiosity):
        """Test resolving a strategy that doesn't exist (creates baseline)"""
        # Arrange
        mock_graphiti.run_cypher.side_effect = [
            [],  # No existing strategy
            [{'strategy_id': '123', 'name': 'Baseline strategy for click'}],  # Created baseline
            []   # NEEDS_INVESTIGATION relationship creation
        ]

        mock_curiosity.identify_gap.return_value = {
            'gap_id': 'gap-456',
            'topic': 'Best practices for click actions'
        }
        
        # Act
        strategy_name, gap_id = await resolver.resolve_strategy(
            "browser.click(element)",
            {}
        )
        
        # Assert
        assert strategy_name == 'Baseline strategy for click'
        assert gap_id == 'gap-456'
    
    @pytest.mark.asyncio
    async def test_record_strategy_usage_with_action_id(self, resolver, mock_graphiti):
        """Test recording strategy usage with existing action"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{'relationship_created': True}]
        
        # Act
        action_id = await resolver.record_strategy_usage(
            "browser.click",
            "Check for disabled properties, then click",
            action_id="action-123"
        )
        
        # Assert
        assert action_id == "action-123"
        
        # Verify Cypher query
        call_args = mock_graphiti.run_cypher.call_args
        assert 'action-123' in str(call_args)
        assert 'USED_STRATEGY' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_record_strategy_usage_without_action_id(self, resolver, mock_graphiti):
        """Test recording strategy usage and creating action"""
        # Arrange
        mock_graphiti.run_cypher.return_value = [{
            'action_id': 'action-456'
        }]
        
        # Act
        action_id = await resolver.record_strategy_usage(
            "browser.click",
            "Check for disabled properties, then click"
        )
        
        # Assert
        assert action_id == "action-456"
        
        # Verify action creation
        call_args = mock_graphiti.run_cypher.call_args
        assert 'browser.click' in str(call_args)
        assert 'CREATE (a:Action' in str(call_args)
    
    @pytest.mark.asyncio
    async def test_evolve_strategy(self, resolver, mock_graphiti):
        """Test strategy evolution based on lesson"""
        # Arrange
        mock_graphiti.run_cypher.side_effect = [
            [{
                'strategy_id': 'strategy-789',
                'name': 'Old strategy (Evolved)'
            }],
            [{'lesson_id': 'lesson-123'}]
        ]

        # Act
        result = await resolver.evolve_strategy(
            "Old strategy",
            "New lesson learned from experience",
            new_priority=8
        )
        
        # Assert
        assert result['strategy_id'] == 'strategy-789'
        assert result['name'] == 'Old strategy (Evolved)'
        assert result['evolved_from'] == 'Old strategy'

        # Verify evolution Cypher
        create_call, lesson_call = mock_graphiti.run_cypher.call_args_list
        create_query, create_params = create_call.args[0], create_call.args[1]
        lesson_query, lesson_params = lesson_call.args[0], lesson_call.args[1]
        assert 'EVOLVED_INTO' in create_query
        assert create_params['strategy_name'] == 'Old strategy'
        assert create_params['evolved_name'] == 'Old strategy (Evolved)'
        assert create_params['new_priority'] == 8
        assert 'INFORMED_BY' in lesson_query
        assert lesson_params['strategy_name'] == 'Old strategy (Evolved)'
    
    @pytest.mark.asyncio
    async def test_resolve_strategy_integration(self, resolver, mock_graphiti, mock_curiosity):
        """Test full strategy resolution integration"""
        # Arrange: No existing strategy
        mock_graphiti.run_cypher.side_effect = [
            [],  # No strategy found
            [{'strategy_id': '123', 'name': 'Baseline strategy for execute'}],  # Created baseline
            []   # NEEDS_INVESTIGATION link
        ]
        
        mock_curiosity.identify_gap.return_value = {
            'gap_id': 'gap-456',
            'topic': 'Best practices for execute actions'
        }
        
        # Act
        strategy_name, gap_id = await resolver.resolve_strategy(
            "terminal.execute('npm --help')",
            {'target': 'npm', 'command': 'npm --help'}
        )
        
        # Assert
        assert 'Baseline strategy for execute' in strategy_name
        assert gap_id == 'gap-456'
        
        # Verify core verb extraction worked
        assert 'execute' in strategy_name


class TestStrategyResolverIntegration:
    """Integration tests for StrategyResolver with CuriosityController"""
    
    @pytest.mark.asyncio
    async def test_full_strategy_learning_cycle(self):
        """Test complete cycle: no strategy → baseline → investigation → evolved strategy"""
        # Arrange
        mock_graphiti = AsyncMock()
        mock_curiosity = AsyncMock()
        mock_curiosity.graphiti = mock_graphiti
        
        # Mock the sequence:
        # 1. No strategy found
        # 2. Baseline created
        # 3. Gap identified
        # 4. Strategy evolved later
        
        mock_graphiti.run_cypher.side_effect = [
            [],  # No existing strategy
            [{'strategy_id': 'baseline-123', 'name': 'Baseline strategy for click'}],  # Created baseline
            [{'relationship_created': True}],  # NEEDS_INVESTIGATION created
            [{'strategy_id': 'evolved-456', 'name': 'Baseline strategy for click (Evolved)'}],  # Evolved later
            [{'lesson_id': 'lesson-789'}]  # Lesson creation for evolved strategy
        ]
        
        mock_curiosity.identify_gap.return_value = {
            'gap_id': 'gap-789',
            'topic': 'Best practices for click actions'
        }
        
        with patch('app.strategy_resolver.get_curiosity_controller', return_value=mock_curiosity):
            resolver = StrategyResolver()
            
            # Act - Phase 1: Resolve strategy (creates baseline)
            strategy_name, gap_id = await resolver.resolve_strategy(
                "browser.click(element)",
                {}
            )
            
            # Assert
            assert 'Baseline strategy for click' in strategy_name
            assert gap_id == 'gap-789'
            
            # Act - Phase 2: Evolve strategy based on learning
            evolution_result = await resolver.evolve_strategy(
                strategy_name,
                "Learned to check for disabled state first"
            )
            
            # Assert
            assert evolution_result['evolved_from'] == strategy_name
            assert '(Evolved)' in evolution_result['name']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])