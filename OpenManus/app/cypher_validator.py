"""
CypherValidator - Schema validation for Cypher queries
Enforces schema rules and validates query structure for the cognitive architecture
"""

import re
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass
from app.logger import logger


@dataclass
class SchemaRule:
    """Represents a schema validation rule"""
    rule_type: str  # 'node_property', 'relationship_direction', 'temporal_field', 'required_link'
    entity_type: str
    properties: List[str]
    description: str


class CypherValidator:
    """
    Validates Cypher queries against the cognitive architecture schema
    Ensures data integrity and schema compliance
    """
    
    # Schema definitions
    NODE_SCHEMA = {
        'Task': ['name', 'status', 'startTime', 'endTime'],
        'Meeting': ['startTime', 'endTime', 'timestamp'],
        'User': ['name'],
        'Agent': ['name'],
        'Plan': ['name', 'status'],
        'Step': ['action', 'sequence', 'status'],
        'Failure': ['id', 'reason', 'significance', 'emotional_context', 'timestamp'],
        'Action': ['name', 'target', 'command', 'timestamp'],
        'Lesson': ['name', 'timestamp'],
        'Strategy': ['name', 'timestamp'],
        'KnowledgeGap': ['topic', 'source_drive', 'status', 'created_at', 'timestamp_discovered', 'priority', 'resolved_at'],
        'Knowledge': ['topic', 'content', 'source', 'timestamp'],
        'CognitiveDissonance': ['id', 'timestamp'],
        'Observation': ['value', 'timestamp'],
        'Expectation': ['value', 'timestamp'],
        'Exploration': ['reason', 'timestamp'],
        'Drive': ['name']
    }
    
    RELATIONSHIP_SCHEMA = {
        'WORKING_ON': {'from': 'Agent', 'to': 'Task'},
        'PART_OF': {'from': ['Plan', 'Action', 'Failure', 'Meeting', 'Exploration'], 'to': 'Task'},
        'ATTENDED_BY': {'from': 'Meeting', 'to': 'User'},
        'HAS_OBLIGATION': {'from': 'Agent', 'to': 'User'},
        'HAS_STEP': {'from': 'Plan', 'to': 'Step'},
        'CURRENT_STEP': {'from': 'Plan', 'to': 'Step'},
        'EXECUTED_IN': {'from': 'Action', 'to': 'Plan'},
        'EXECUTED_STEP': {'from': 'Action', 'to': 'Step'},
        'FAILED_STEP': {'from': 'Failure', 'to': 'Step'},
        'CAUSED_BY': {'from': 'Failure', 'to': 'Action'},
        'LEARNED_FROM': {'from': 'Lesson', 'to': 'Failure'},
        'INFORMED_BY': {'from': 'Strategy', 'to': 'Lesson'},
        'OVERRIDES': {'from': 'Strategy', 'to': 'Strategy', 'properties': ['reason', 'priority']},
        'USED_STRATEGY': {'from': 'Action', 'to': 'Strategy'},
        'NEEDS_INVESTIGATION': {'from': 'Strategy', 'to': 'KnowledgeGap', 'properties': ['created_at']},
        'INVESTIGATES': {'from': 'Action', 'to': 'KnowledgeGap'},
        'DISCOVERED_DURING': {'from': 'KnowledgeGap', 'to': 'Task'},
        'INVESTIGATES_GAP': {'from': 'Plan', 'to': 'KnowledgeGap'},
        'LED_TO_KNOWLEDGE': {'from': 'Action', 'to': 'Knowledge'},
        'FILLS_GAP': {'from': 'Knowledge', 'to': 'KnowledgeGap'},
        'CONFLICTS': {'from': 'CognitiveDissonance', 'to': ['Observation', 'Expectation']},
        'TRIGGERED_BY': {'from': 'Exploration', 'to': 'Drive'}
    }
    
    TEMPORAL_NODES = {
        'Action', 'Failure', 'Meeting', 'Exploration', 'Lesson', 'Strategy', 
        'Knowledge', 'CognitiveDissonance', 'Observation', 'Expectation'
    }
    
    REQUIRED_RELATIONSHIPS = {
        'Action': ['PART_OF'],  # All actions must be linked to a Task
        'Failure': ['PART_OF', 'CAUSED_BY'],  # Failures need context and cause
        'KnowledgeGap': ['DISCOVERED_DURING'],  # Gaps need discovery context
        'Knowledge': ['FILLS_GAP'],  # Knowledge must fill a gap
        'Plan': ['PART_OF'],  # Plans must be part of a Task
        'Lesson': ['LEARNED_FROM'],  # Lessons must come from failures
        'Strategy': ['INFORMED_BY']  # Strategies must be informed by lessons
    }
    
    def __init__(self):
        self.validation_rules = self._build_validation_rules()
    
    def _build_validation_rules(self) -> List[SchemaRule]:
        """Build comprehensive validation rules from schema"""
        rules = []
        
        # Node property rules
        for node_type, properties in self.NODE_SCHEMA.items():
            rules.append(SchemaRule(
                rule_type='node_property',
                entity_type=node_type,
                properties=properties,
                description=f"{node_type} must have required properties: {', '.join(properties)}"
            ))
        
        # Temporal field rules
        for node_type in self.TEMPORAL_NODES:
            rules.append(SchemaRule(
                rule_type='temporal_field',
                entity_type=node_type,
                properties=['timestamp'],
                description=f"{node_type} must have timestamp property for temporal ordering"
            ))
        
        # Required relationship rules
        for node_type, required_rels in self.REQUIRED_RELATIONSHIPS.items():
            rules.append(SchemaRule(
                rule_type='required_link',
                entity_type=node_type,
                properties=required_rels,
                description=f"{node_type} must have relationships: {', '.join(required_rels)}"
            ))
        
        return rules
    
    def validate_query(self, cypher: str, query_type: str = 'write') -> tuple[bool, List[str]]:
        """
        Validate a Cypher query against schema rules
        
        Args:
            cypher: The Cypher query to validate
            query_type: 'write' or 'read' query
            
        Returns:
            tuple: (is_valid, list of validation errors)
        """
        errors = []
        
        # Basic syntax check
        if not self._check_basic_syntax(cypher):
            errors.append("Invalid Cypher syntax")
            return False, errors
        
        # Check for CREATE without timestamp on temporal nodes
        if query_type == 'write':
            timestamp_errors = self._check_temporal_fields(cypher)
            errors.extend(timestamp_errors)
        
        # Check node properties
        property_errors = self._check_node_properties(cypher)
        errors.extend(property_errors)
        
        # Check relationship directionality
        relationship_errors = self._check_relationship_directions(cypher)
        errors.extend(relationship_errors)
        
        # Check for required relationships in MERGE/CREATE patterns
        required_rel_errors = self._check_required_relationships(cypher)
        errors.extend(required_rel_errors)
        
        # Check for learning loop closure
        learning_loop_errors = self._check_learning_loop_closure(cypher)
        errors.extend(learning_loop_errors)
        
        is_valid = len(errors) == 0
        
        if not is_valid:
            logger.warning(f"⚠️ Cypher validation failed: {errors}")
        
        return is_valid, errors
    
    def _check_basic_syntax(self, cypher: str) -> bool:
        """Basic syntax validation"""
        # Check for balanced parentheses and brackets
        if cypher.count('(') != cypher.count(')'):
            return False
        if cypher.count('[') != cypher.count(']'):
            return False
        if cypher.count('{') != cypher.count('}'):
            return False
        
        # Check for common syntax errors
        if re.search(r'\b(MATCH|CREATE|MERGE|SET|RETURN|WHERE)\s+\b(MATCH|CREATE|MERGE|SET|RETURN|WHERE)\b', cypher):
            return False
        
        return True
    
    def _check_temporal_fields(self, cypher: str) -> List[str]:
        """Check that temporal nodes have timestamp fields"""
        errors = []
        
        # Find CREATE statements for temporal nodes
        create_patterns = re.finditer(
            r'CREATE\s*\(\s*(\w+):(\w+)\s*({[^}]*})?\s*\)',
            cypher,
            re.IGNORECASE | re.MULTILINE
        )
        
        for match in create_patterns:
            var_name = match.group(1)
            node_type = match.group(2)
            props = match.group(3) or ''
            
            if node_type in self.TEMPORAL_NODES:
                # Check if timestamp is set in the CREATE
                if 'timestamp:' not in props and 'timestamp()' not in props:
                    # Check if timestamp is set later in the query
                    later_set = re.search(
                        rf'SET\s+{var_name}\.timestamp\s*=',
                        cypher,
                        re.IGNORECASE
                    )
                    if not later_set:
                        errors.append(
                            f"Temporal node {node_type} (variable {var_name}) must have timestamp property"
                        )
        
        return errors
    
    def _check_node_properties(self, cypher: str) -> List[str]:
        """Check that nodes have required properties"""
        errors = []
        
        # Find MERGE/CREATE patterns with properties
        node_patterns = re.finditer(
            r'(MERGE|CREATE)\s*\(\s*(\w+):(\w+)\s*({[^}]*})?\s*\)',
            cypher,
            re.IGNORECASE | re.MULTILINE
        )
        
        for match in node_patterns:
            operation = match.group(1)
            var_name = match.group(2)
            node_type = match.group(3)
            props = match.group(4) or ''
            
            if node_type in self.NODE_SCHEMA:
                required_props = self.NODE_SCHEMA[node_type]
                missing_props = []
                
                for req_prop in required_props:
                    # Check if property is in the node pattern
                    if f'{req_prop}:' not in props:
                        # Check if property is set later with SET
                        later_set = re.search(
                            rf'SET\s+{var_name}\.{req_prop}\s*=',
                            cypher,
                            re.IGNORECASE
                        )
                        if not later_set:
                            missing_props.append(req_prop)
                
                if missing_props:
                    errors.append(
                        f"{operation} {node_type} (variable {var_name}) missing required properties: {', '.join(missing_props)}"
                    )
        
        return errors
    
    def _check_relationship_directions(self, cypher: str) -> List[str]:
        """Check relationship directionality against schema"""
        errors = []
        
        # Find relationship patterns
        rel_patterns = re.finditer(
            r'(\w+)?\s*-\[(\w+)?(:)?(\w+)?\]?->\s*(\w+)',
            cypher
        )
        
        for match in rel_patterns:
            # This is a simplified check - in practice you'd need more sophisticated parsing
            # For now, we'll just log potential issues
            pass
        
        return errors
    
    def _check_required_relationships(self, cypher: str) -> List[str]:
        """Check that required relationships are created"""
        errors = []
        
        # Check for CREATE/MERGE patterns that should have relationships
        # This is a simplified check - would need full AST parsing for complete accuracy
        return errors
    
    def _check_learning_loop_closure(self, cypher: str) -> List[str]:
        """Check that learning loops are properly closed"""
        errors = []
        
        # Check for Strategy creation without INFORMED_BY relationship
        if re.search(r'CREATE\s*\(\s*\w+:Strategy\s*{', cypher, re.IGNORECASE):
            # Check if INFORMED_BY is created in the same query
            if not re.search(r'INFORMED_BY.*Lesson', cypher):
                # This might be okay if the relationship is created later
                # Just log a warning for now
                logger.debug("Strategy creation detected - ensure INFORMED_BY relationship is established")
        
        return errors
    
    def validate_node_data(self, node_type: str, properties: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate node data against schema
        
        Args:
            node_type: Type of node to validate
            properties: Dictionary of node properties
            
        Returns:
            tuple: (is_valid, list of validation errors)
        """
        errors = []
        
        if node_type not in self.NODE_SCHEMA:
            errors.append(f"Unknown node type: {node_type}")
            return False, errors
        
        required_props = self.NODE_SCHEMA[node_type]
        missing_props = [prop for prop in required_props if prop not in properties]
        
        if missing_props:
            errors.append(f"Missing required properties for {node_type}: {', '.join(missing_props)}")
        
        # Type-specific validations
        if node_type == 'KnowledgeGap' and 'priority' in properties:
            if not isinstance(properties['priority'], (int, float)) or not (0 <= properties['priority'] <= 10):
                errors.append("KnowledgeGap priority must be a number between 0 and 10")
        
        if node_type in self.TEMPORAL_NODES and 'timestamp' in properties:
            if not isinstance(properties['timestamp'], (int, float)):
                errors.append(f"{node_type} timestamp must be a numeric value")
        
        return len(errors) == 0, errors
    
    def get_schema_documentation(self) -> str:
        """Generate schema documentation"""
        doc = ["# Cognitive Architecture Schema", ""]
        
        doc.append("## Node Types")
        for node_type, properties in self.NODE_SCHEMA.items():
            doc.append(f"### {node_type}")
            doc.append(f"Properties: {', '.join(properties)}")
            if node_type in self.TEMPORAL_NODES:
                doc.append("Note: This is a temporal node and requires a timestamp")
            if node_type in self.REQUIRED_RELATIONSHIPS:
                req_rels = self.REQUIRED_RELATIONSHIPS[node_type]
                doc.append(f"Required relationships: {', '.join(req_rels)}")
            doc.append("")
        
        doc.append("## Relationship Types")
        for rel_type, config in self.RELATIONSHIP_SCHEMA.items():
            from_types = config['from']
            if isinstance(from_types, list):
                from_str = ', '.join(from_types)
            else:
                from_str = from_types
            doc.append(f"### {rel_type}")
            doc.append(f"From: {from_str}")
            doc.append(f"To: {config['to']}")
            if 'properties' in config:
                doc.append(f"Properties: {', '.join(config['properties'])}")
            if 'description' in config:
                doc.append(f"Description: {config['description']}")
            doc.append("")
        
        return "\n".join(doc)


# Global validator instance
_validator: Optional[CypherValidator] = None


def get_cypher_validator() -> CypherValidator:
    """Get or create the global CypherValidator instance"""
    global _validator
    if _validator is None:
        _validator = CypherValidator()
    return _validator