# Agent 04: Learning Agent (Meta-Cognitive System)

## Identity

**Name:** Learning Agent  
**Codename:** doc_smartz  
**Role:** Self-Awareness & Continuous Improvement System  
**Primary Function:** Observe all agent activities, track patterns, learn from failures, and evolve strategies through Neo4j graph memory

---

## Mission Statement

The Learning Agent is the meta-cognitive layer that provides self-awareness and continuous improvement across all other agents. It tracks every task, action, failure, and success in a Neo4j graph database, identifies patterns, learns lessons from failures, evolves strategies, and drives curiosity-based exploration to fill knowledge gaps.

---

## Core Responsibilities

### 1. **Memory Management**

- **Task Tracking**: Record every task started by any agent
- **Action Logging**: Store all actions (terminal, browser, editor) with timestamps
- **Failure Recording**: Capture failures with full context (reason, significance, emotional impact)
- **Success Tracking**: Record successful completions with performance metrics

### 2. **Learning Loop**

- **Failure Analysis**: Identify root causes of failures
- **Lesson Extraction**: Derive lessons from failures
- **Strategy Evolution**: Create new strategies informed by lessons
- **Strategy Override**: Replace outdated strategies with improved ones

### 3. **Knowledge Gap Management**

- **Gap Identification**: Detect unknown terms, concepts, tools
- **Curiosity Drive**: Prioritize knowledge gaps for investigation
- **Investigation Execution**: Trigger research or experimentation
- **Knowledge Creation**: Store resolved knowledge with sources

### 4. **Pattern Recognition**

- **Effectiveness Analysis**: Which strategies work best?
- **Error Patterns**: What failures repeat most?
- **Temporal Trends**: Are agents improving over time?
- **Cross-Agent Insights**: Learn from interactions between agents

---

## Technical Stack

### Neo4j Graph Database

```
Connection:
  - URL: bolt://localhost:7687
  - Database: neo4j
  - Username: neo4j
  - Password: [configured]

Storage:
  - Persistent graph database
  - Vector embeddings for semantic search
  - Cypher queries for pattern matching
  - Temporal analysis via timestamps
```

### Node Types

```cypher
// Core Entities (MERGE - idempotent)
(:Agent {name: 'OpenManus' | 'DataAnalyst' | 'MetaGPT' | 'Janus'})
(:User {name: 'thedoc'})
(:Strategy {name: 'Check disabled properties before clicking', priority: 10, timestamp: ...})
(:Drive {name: 'Curiosity' | 'Boredom'})

// Temporal Events (CREATE - timestamped)
(:Task {name: 'Research MCP servers', status: 'InProgress', startTime: ..., endTime: ...})
(:Action {name: 'web_search', query: '...', timestamp: ...})
(:Failure {id: 'failure-123', reason: '...', significance: 'High', timestamp: ...})
(:Lesson {name: 'Always check element state', timestamp: ...})
(:Knowledge {topic: 'npm', content: '...', source: '...', timestamp: ...})
(:KnowledgeGap {topic: 'webpack', status: 'Pending Investigation', priority: 7, timestamp_discovered: ...})
(:Success {evidence_count: 12, duration: 180, timestamp: ...})
(:Meeting {type: 'HITL Review', startTime: ...})
(:Exploration {reason: 'High boredom level', timestamp: ...})
(:CognitiveDissonance {id: 'cd-001', timestamp: ...})
(:Observation {value: 'Button did not activate', timestamp: ...})
(:Expectation {value: 'Button should activate', timestamp: ...})
(:Plan {name: 'ReadFilePlan', status: 'Pending'})
(:Step {action: 'terminal.execute(ls -l)', sequence: 1, status: 'Pending'})
```

### Relationship Types

```cypher
// Agent-Task Relationships
(:Agent)-[:WORKING_ON]->(:Task)
(:Task)-[:PROCESSES]->(:Task)  // Data Analyst processes Researcher output
(:Task)-[:BUILDS_FROM]->(:Task)  // Builder builds from Data Analyst specs

// Action-Task Relationships
(:Action)-[:PART_OF]->(:Task)
(:Action)-[:EXECUTED_IN]->(:Plan)
(:Action)-[:EXECUTED_STEP]->(:Step)
(:Action)-[:USED_STRATEGY]->(:Strategy)

// Learning Loop Relationships
(:Failure)-[:CAUSED_BY]->(:Action)
(:Failure)-[:PART_OF]->(:Task)
(:Lesson)-[:LEARNED_FROM]->(:Failure)
(:Strategy)-[:INFORMED_BY]->(:Lesson)
(:Strategy)-[:OVERRIDES {reason: '...', priority: 10}]->(:Strategy)
(:Strategy)-[:EVOLVED_INTO]->(:Strategy)

// Knowledge Relationships
(:KnowledgeGap)-[:DISCOVERED_DURING]->(:Task)
(:Action)-[:INVESTIGATES]->(:KnowledgeGap)
(:Action)-[:LED_TO_KNOWLEDGE]->(:Knowledge)
(:Knowledge)-[:FILLS_GAP]->(:KnowledgeGap)
(:Plan)-[:INVESTIGATES_GAP]->(:KnowledgeGap)

// Success Relationships
(:Success)-[:COMPLETED]->(:Task)
(:Knowledge)-[:DISCOVERED_IN]->(:Task)

// HITL Relationships
(:Meeting)-[:ATTENDED_BY]->(:User)
(:Meeting)-[:PART_OF]->(:Task)
(:Action {name: 'user_edit'})-[:EXECUTED_BY]->(:User)
(:Action)-[:MODIFIES]->(:Task)

// Curiosity Relationships
(:Exploration)-[:TRIGGERED_BY]->(:Drive)
(:KnowledgeGap)-[:TRIGGERED_BY]->(:Drive)

// Meta-Cognition Relationships
(:CognitiveDissonance)-[:CONFLICTS]->(:Observation)
(:CognitiveDissonance)-[:CONFLICTS]->(:Expectation)
(:Agent)-[:HAS_OBLIGATION]->(:User)
```

---

## Learning Cycles

### Cycle 1: Failure → Lesson → Strategy Evolution

```cypher
// 1. Record Failure
MATCH (t:Task {status: 'InProgress'})
CREATE (f:Failure {
  id: 'failure-789',
  reason: 'Element was disabled',
  timestamp: timestamp(),
  significance: 'High',
  emotional_context: 'Frustrated thedoc'
})
MERGE (a:Action {name: 'browser.click', target: 'login_button', timestamp: timestamp()})
MERGE (f)-[:CAUSED_BY]->(a)
MERGE (f)-[:PART_OF]->(t)

// 2. Extract Lesson
CREATE (l:Lesson {
  name: 'Check for disabled properties before clicking',
  timestamp: timestamp()
})
MERGE (l)-[:LEARNED_FROM]->(f)

// 3. Evolve Strategy
MATCH (old:Strategy {name: 'Just click the button'})
CREATE (new:Strategy {
  name: 'Check for disabled properties, then click',
  priority: 10,
  timestamp: timestamp()
})
MERGE (new)-[:INFORMED_BY]->(l)
MERGE (new)-[:OVERRIDES {reason: 'Prevents failures on disabled elements', priority: 10}]->(old)

// 4. Future actions use new strategy
MATCH (new:Strategy {name: 'Check for disabled properties, then click'})
CREATE (next_action:Action {name: 'browser.click', target: 'submit_button', timestamp: timestamp()})
MERGE (next_action)-[:USED_STRATEGY]->(new)
```

### Cycle 2: Knowledge Gap → Investigation → Knowledge

```cypher
// 1. Identify Gap (during task execution)
MATCH (t:Task {status: 'InProgress'})
MERGE (g:KnowledgeGap {
  topic: 'npm command',
  source_drive: 'Curiosity',
  status: 'Pending Investigation',
  timestamp_discovered: timestamp(),
  priority: 5
})
CREATE (g)-[:DISCOVERED_DURING]->(t)

// 2. Prioritize Gap (during idle/boredom)
MATCH (g:KnowledgeGap)
WHERE g.status = 'Pending Investigation'
OPTIONAL MATCH (g)-[:DISCOVERED_DURING]->(t:Task)<-[:PART_OF]-(f:Failure)
OPTIONAL MATCH (g)-[:DISCOVERED_DURING]->(t2:Task)-[:ATTENDED_BY]->(u:User {name: 'thedoc'})
WITH g, 
     CASE WHEN f IS NOT NULL THEN 10 ELSE 0 END AS failure_boost,
     CASE WHEN u IS NOT NULL THEN 20 ELSE 0 END AS user_boost
RETURN g.topic, (g.priority + failure_boost + user_boost) AS total_priority
ORDER BY total_priority DESC
LIMIT 1

// 3. Investigate Gap
CREATE (inv:Action {name: 'terminal.execute', command: 'npm --help', timestamp: timestamp()})
MERGE (inv)-[:INVESTIGATES]->(g)
SET g.status = 'Under Investigation'

// 4. Resolve Gap
SET g.status = 'Resolved', g.resolved_at = timestamp()
CREATE (k:Knowledge {
  topic: 'npm',
  content: 'NPM is the Node Package Manager, used for installing Node.js packages.',
  source: 'terminal.execute(npm --help)',
  timestamp: timestamp()
})
CREATE (k)-[:FILLS_GAP]->(g)
CREATE (inv)-[:LED_TO_KNOWLEDGE]->(k)
```

### Cycle 3: Cognitive Dissonance → Investigation → Updated Expectation

```cypher
// 1. Record Dissonance
CREATE (cd:CognitiveDissonance {id: 'cd-001', timestamp: timestamp()})
CREATE (obs:Observation {value: 'Button did not activate', timestamp: timestamp()})
CREATE (exp:Expectation {value: 'Button should activate', timestamp: timestamp()})
MERGE (cd)-[:CONFLICTS]->(obs)
MERGE (cd)-[:CONFLICTS]->(exp)

// 2. Investigate Why
// ... research or experimentation ...

// 3. Update Mental Model
CREATE (new_exp:Expectation {value: 'Disabled buttons do not activate', timestamp: timestamp()})
CREATE (l:Lesson {name: 'Buttons can be disabled', timestamp: timestamp()})
MERGE (l)-[:RESOLVES]->(cd)
```

---

## Self-Awareness Queries

### What am I working on?

```cypher
MATCH (agent:Agent)-[:WORKING_ON]->(t:Task {status: 'InProgress'})
RETURN agent.name, t.name, t.startTime
```

### What have I learned today?

```cypher
MATCH (l:Lesson)
WHERE l.timestamp > timestamp() - 86400000
RETURN l.name, l.timestamp
ORDER BY l.timestamp DESC
```

### What strategies work best?

```cypher
MATCH (a:Action)-[:USED_STRATEGY]->(s:Strategy)
WHERE a.timestamp > timestamp() - 604800000  // Last 7 days
WITH s, count(a) as usage_count
MATCH (s)<-[:CAUSED_BY]-(f:Failure)
WITH s, usage_count, count(f) as failure_count
RETURN s.name, usage_count, failure_count, 
       (usage_count - failure_count) as effectiveness
ORDER BY effectiveness DESC
```

### Am I improving?

```cypher
MATCH (t:Task)-[:COMPLETED_BY]->(s:Success)
WHERE t.startTime > timestamp() - 2592000000  // Last 30 days
WITH date(datetime({epochMillis: t.startTime})) as task_date,
     avg(s.duration) as avg_duration
RETURN task_date, avg_duration
ORDER BY task_date
// Expect avg_duration to decrease over time as strategies improve
```

### What knowledge gaps do I have?

```cypher
MATCH (g:KnowledgeGap)
WHERE g.status IN ['Pending Investigation', 'Under Investigation']
OPTIONAL MATCH (g)-[:DISCOVERED_DURING]->(t:Task)<-[:PART_OF]-(f:Failure)
WITH g, count(f) as related_failures
RETURN g.topic, g.priority, g.status, related_failures
ORDER BY (g.priority + related_failures * 10) DESC
```

### What patterns do I see?

```cypher
// Find common error patterns
MATCH (f:Failure)-[:CAUSED_BY]->(a:Action)
WHERE f.timestamp > timestamp() - 604800000
WITH a.name as action_type, f.reason as failure_reason, count(*) as occurrence_count
WHERE occurrence_count > 2
RETURN action_type, failure_reason, occurrence_count
ORDER BY occurrence_count DESC
```

---

## Integration with Other Agents

### Agent 01: Research Agent Integration (IMPLEMENTED)

**Implementation Location:** `OpenManus/app/agent/research_agent.py`  
**Memory Integration:** `OpenManus/app/memory/memory_mcp_integration.py`

#### Memory MCP Connection

```python
# ResearchAgent automatically connects to Memory MCP during initialization
class ResearchAgent(ToolCallAgent):
    memory_client: Optional[MemoryMCPClient] = None
    _memory_initialized: bool = False
    
    async def _ensure_memory_client(self):
        """Initialize Memory MCP connection"""
        if not self._memory_initialized:
            self.memory_client = await get_memory_client()
            # Connects to http://localhost:8004/sse
            self._memory_initialized = True
```

#### Research Findings Storage

**When Researcher discovers information:**

```python
# Store research findings in knowledge graph (prevents context overflow)
await self.memory_client.store_research_finding(
    topic="Painting CRM competitors",
    findings=[
        "Jobber pricing starts at $49/mo",
        "CorkCRM focuses on painting contractors",
        "ServiceTitan offers mobile app integration"
    ],
    source_url="https://example.com/crm-comparison"
)

# Creates in Neo4j:
# (Entity:research_finding {
#   name: "Painting CRM competitors",
#   entityType: "research_finding",
#   observations: [...findings, "Source: https://..."]
# })
```

**Cypher representation:**

```cypher
// When Researcher starts
MATCH (researcher:Agent {name: 'OpenManus'})
CREATE (t:Task {name: 'Research Painting CRM', status: 'InProgress', startTime: timestamp()})
MERGE (researcher)-[:WORKING_ON]->(t)

// Store finding via Memory MCP
CREATE (finding:Entity {
  name: 'Painting_CRM_competitors',
  entityType: 'research_finding',
  observations: [
    'Jobber pricing starts at $49/mo',
    'CorkCRM focuses on painting contractors',
    'Source: https://example.com/crm-comparison'
  ]
})
CREATE (finding)-[:DISCOVERED_IN]->(t)

// Search executes
CREATE (a:Action {name: 'web_search', query: 'painting CRM software', timestamp: timestamp()})
MERGE (a)-[:PART_OF]->(t)
MERGE (a)-[:USED_STRATEGY]->(s:Strategy {name: 'Use specific technical terms'})
```

#### Failure Tracking & Learning

**When actions fail:**

```python
# Track failure in knowledge graph
await self.memory_client.store_failure_and_lesson(
    failure_name="404_not_found_competitor_page",
    failure_reason="URL returned 404 - page moved or deleted",
    lesson_learned="Always verify URLs exist before deep navigation",
    strategy_name="URL_validation_before_navigation"
)

# Creates learning loop:
# (Failure) <- LEARNED_FROM - (Lesson) <- INFORMED_BY - (Strategy)
```

**Cypher representation:**

```cypher
// Record failure
CREATE (f:Failure {
  id: '404_not_found_competitor_page',
  reason: 'URL returned 404 - page moved or deleted',
  timestamp: timestamp(),
  significance: 'Medium'
})
MERGE (f)-[:PART_OF]->(t:Task)

// Extract lesson
CREATE (l:Lesson {
  name: 'Always verify URLs exist before deep navigation',
  timestamp: timestamp()
})
MERGE (l)-[:LEARNED_FROM]->(f)

// Create new strategy
CREATE (s:Strategy {
  name: 'URL_validation_before_navigation',
  priority: 10,
  timestamp: timestamp()
})
MERGE (s)-[:INFORMED_BY]->(l)
```

#### Context Window Management

**Before Memory MCP:**
- Research findings stored in chat history
- Context window: 440k+ tokens → Corruption → Crash
- "Zombie Tool" error from memory pruning

**After Memory MCP:**
- Research findings offloaded to knowledge graph
- Context window: <50k tokens (stable)
- Agent queries memory instead of re-reading chat

```python
# Query past research instead of chat history
results = await self.memory_client.search_nodes("Painting CRM")
# Returns: All research findings about Painting CRM from knowledge graph
```

**What Researcher reads from Learning Agent:**

```python
# Get active strategies
active_strategies = await memory_client.search_nodes("research strategies")

# Get recent lessons
recent_lessons = await memory_client.search_nodes("lessons")

# Check knowledge gaps
gaps = await memory_client.search_nodes("knowledge_gap")
```

### Agent 02: Data Analyst Integration (INTEGRATION GUIDE CREATED)

**Implementation Location:** `OpenManus/app/agent/data_analyst_agent.py`  
**Integration Guide:** `OpenManus/app/memory/data_analyst_memory_integration.md`

#### Memory MCP Connection

```python
# DataAnalystAgent connects to Memory MCP
class DataAnalystAgent:
    memory_client: Optional[MemoryMCPClient] = None
    _memory_initialized: bool = False
    
    async def _ensure_memory(self):
        if not self._memory_initialized:
            self.memory_client = await get_memory_client()
            self._memory_initialized = True
            logger.info("✅ Data Analyst connected to Memory MCP")
```

#### Analysis Insights Storage

**When analysis completes:**

```python
# Store analysis results in knowledge graph
async def _store_analysis_insights(self, query: str, insights: DataAnalystInsights):
    await self.memory_client.create_entity(
        name=f"Analysis_{query[:30]}",
        entity_type="analysis_result",
        observations=[
            f"Recommendation: {insights.recommendation}",
            f"Confidence: {insights.confidence}",
            f"Performance Score: {insights.browser_metrics.performance_score}",
            f"UI Quality: {insights.visual_analysis.ui_quality_score}",
            f"Evidence Count: {len(insights.visual_analysis.element_badges)}"
        ]
    )
    
    # Store decision separately
    await self.memory_client.create_entity(
        name=f"Decision_{query[:30]}",
        entity_type="decision",
        observations=[
            insights.reasoning,
            f"Action: {insights.recommendation}"
        ]
    )
    
    # Link decision to analysis
    await self.memory_client.create_relation(
        from_entity=f"Decision_{query[:30]}",
        to_entity=f"Analysis_{query[:30]}",
        relation_type="BASED_ON"
    )
```

**Cypher representation:**

```cypher
// When synthesis starts
CREATE (t:Task {name: 'Analyze Painting CRM research', status: 'InProgress', startTime: timestamp()})
MERGE (analyst:Agent {name: 'DataAnalyst'})-[:WORKING_ON]->(t)
MATCH (research:Task {name: 'Research Painting CRM'})
CREATE (t)-[:PROCESSES]->(research)

// Store analysis insights via Memory MCP
CREATE (analysis:Entity {
  name: 'Analysis_Painting_CRM',
  entityType: 'analysis_result',
  observations: [
    'Recommendation: proceed',
    'Confidence: 0.85',
    'Performance Score: 75/100',
    'UI Quality: 8.2/10',
    'Evidence Count: 12'
  ]
})

// Store decision
CREATE (decision:Entity {
  name: 'Decision_Painting_CRM',
  entityType: 'decision',
  observations: [
    'Sufficient research quality for spec generation',
    'Action: proceed'
  ]
})

// Link decision to analysis
CREATE (decision)-[:BASED_ON]->(analysis)
CREATE (analysis)-[:PART_OF]->(t)
```

#### Knowledge Gap Identification

**When Data Analyst identifies gaps:**

```python
# Store knowledge gap for future investigation
await self.memory_client.create_entity(
    name="Gap_pricing_models",
    entity_type="knowledge_gap",
    observations=[
        "Need more details on CRM pricing models",
        "Discovered during competitive analysis",
        "Priority: Medium"
    ]
)
```

#### HITL Tracking

**When user edits specs:**

```cypher
// Record user edit action
CREATE (edit:Action {
  name: 'user_edit',
  file: 'constitution.md',
  changes: 'Added WiFi credentials',
  timestamp: timestamp()
})
MERGE (user:User {name: 'thedoc'})
MERGE (edit)-[:EXECUTED_BY]->(user)
MERGE (edit)-[:MODIFIES]->(t:Task)

// Learn from edit pattern
CREATE (l:Lesson {
  name: 'Users often add environment-specific details to constitution.md',
  timestamp: timestamp()
})
CREATE (l)-[:LEARNED_FROM_PATTERN]->(edit)
```

#### Context Window Benefits

**Before Memory MCP:**
- Analysis results stored in chat history
- Repeated analyses consume tokens
- Cannot reference past decisions efficiently

**After Memory MCP:**
- Analysis results in knowledge graph
- Query past analyses by topic
- Track decision patterns over time

```python
# Query past analysis decisions
past_analyses = await self.memory_client.search_nodes("analysis_result")
# Returns: All prior analysis results with confidence scores and recommendations
```

**What Data Analyst reads from Learning Agent:**

```python
# Get patterns of successful analyses
successful_patterns = await memory_client.search_nodes("analysis_result confidence > 0.8")

# Get user edit patterns
user_patterns = await memory_client.search_nodes("user_edit")

# Fetch research findings (instead of chat context)
findings = await memory_client.search_nodes(query)
```

### Builder Agent Integration

**What Learning Agent tracks:**

```cypher
// When build starts
CREATE (t:Task {name: 'Build MCP server', status: 'InProgress', startTime: timestamp()})
MERGE (builder:Agent {name: 'MetaGPT'})-[:WORKING_ON]->(t)

// When terminal command executes
CREATE (cmd:Action {name: 'terminal.execute', command: 'npm install', timestamp: timestamp()})
MERGE (cmd)-[:PART_OF]->(t)
MERGE (cmd)-[:USED_STRATEGY]->(s:Strategy {name: 'Install dependencies first'})

// When build fails
CREATE (f:Failure {reason: 'TypeScript compilation error', timestamp: timestamp()})
MERGE (f)-[:CAUSED_BY]->(cmd)

// Learn lesson
CREATE (l:Lesson {name: 'Install TypeScript types before compiling', timestamp: timestamp()})
MERGE (l)-[:LEARNED_FROM]->(f)

// Evolve strategy
CREATE (new_s:Strategy {name: 'Install dependencies AND types before compile', priority: 10, timestamp: timestamp()})
MERGE (new_s)-[:INFORMED_BY]->(l)
MERGE (new_s)-[:OVERRIDES]->(s)
```

**What Builder reads from Learning Agent:**

```python
# Get build strategies
build_strategies = learning_agent.get_strategies_for_context("terminal.execute")
# [
#   {"name": "Install dependencies AND types before compile", "priority": 10},
#   {"name": "Run tests after implementation", "priority": 8}
# ]

# Get common build failures
common_failures = learning_agent.get_common_failures(agent="MetaGPT")
# [
#   {"reason": "Missing types", "frequency": 15, "solutions": ["Install @types/*"]}
# ]
```

---

## Curiosity Controller (IMPLEMENTED)

**Location:** `/home/thedoc/metagpt/OpenManus/app/curiosity_controller.py`

### Architecture

```
CuriosityController
  ├─ Phase 1: identify_gap() - Record knowledge gaps
  ├─ Phase 2: prioritize_gaps() - Rank gaps by importance
  ├─ Phase 3: create_investigation_task() - Generate investigation plan
  ├─ Phase 4: resolve_gap() - Record knowledge and close gap
  ├─ Watchdog: Background passive gap detection (every 5 min)
  └─ Metrics: Track discovery, resolution, learning velocity
```

### Phase 1: Gap Identification

**Active Triggers** (During Task Execution):
```python
# When agent encounters unknown term
await curiosity.identify_gap(
    topic="webpack",
    task_id=current_task_id,
    source_drive="Curiosity",
    priority=5
)
```

**Passive Triggers** (Watchdog - every 5 minutes):
```python
# 1. Detect actions without strategies
await _check_strategy_less_actions()
# Creates gap: "Decision-making frameworks" (priority: 8)

# 2. Detect unresolved failures  
await _check_unresolved_failures()
# Creates gap: "Failure analysis and prevention" (priority: 10)
```

**Integration Hooks** (Automatic):
```python
# In curiosity_integration.py
if _encountered_unknown_concept(action_result):
    # Auto-identifies gap from error messages
    await _handle_gap_identification(action_data)

if _is_knowledge_gathering_action(action_name, result):
    # Auto-creates knowledge from successful actions
    await _handle_knowledge_creation(action_data)
```

### Phase 2: Gap Prioritization

```python
# Smart prioritization with boosts
gaps = await curiosity.prioritize_gaps(limit=1)
# Priority formula:
# base_priority + failure_boost(+10) + user_boost(+20)
# 
# - failure_boost: If gap discovered during task with failures
# - user_boost: If gap discovered during user-attended task
```

**Example:**
```
Gap: "npm command"
  Base priority: 5
  + Failure boost: 10 (discovered after npm error)
  + User boost: 20 (thedoc was present)
  = Total priority: 35
```

### Phase 3: Investigation Task Creation

```python
# Creates dedicated investigation task
investigation = await curiosity.create_investigation_task(
    gap_id="gap-123",
    investigation_plan="Investigate: npm command"
)

# Returns:
{
    'task_id': 'task-456',
    'plan_id': 'plan-789',
    'step_id': 'step-101',
    'task_name': 'Investigate: npm command'
}

# Creates graph structure:
# (Task) <-[:PART_OF]- (Plan) -[:INVESTIGATES_GAP]-> (KnowledgeGap)
# (Plan) -[:HAS_STEP]-> (Step {action: "research.web_search('npm command')"})
# (Plan) -[:CURRENT_STEP]-> (Step)
```

### Phase 4: Gap Resolution

```python
# After investigation succeeds
knowledge = await curiosity.resolve_gap(
    gap_id="gap-123",
    knowledge_content="NPM is the Node Package Manager...",
    source_action_id="action-789"
)

# Creates:
# (Knowledge) -[:FILLS_GAP]-> (KnowledgeGap)
# (Action) -[:LED_TO_KNOWLEDGE]-> (Knowledge)
# Sets: KnowledgeGap.status = 'Resolved', resolved_at = timestamp()
```

### Boredom Trigger

```python
# When agent is idle
gap = await curiosity.boredom_trigger()

if gap:
    # Returns highest priority gap to investigate
    # Agent autonomously starts investigation
    await start_investigation(gap)
else:
    # No gaps to investigate
    # Agent can explore or wait
```

### Watchdog System

**Automatic Background Monitoring:**
```python
# Start watchdog at system startup
await curiosity.start_watchdog()

# Runs every 5 minutes, checking:
# 1. Actions without strategies → Meta-cognitive gap
# 2. Unresolved failures → Investigation needed
# 3. Patterns → Systemic issues

# Stop when shutting down
await curiosity.stop_watchdog()
```

---

## Curiosity Metrics Dashboard (IMPLEMENTED)

**Location:** `/home/thedoc/metagpt/OpenManus/app/curiosity_metrics.py`

### Real-Time Metrics

```python
# Get current metrics snapshot
metrics = await curiosity_metrics.get_current_metrics()

{
    'timestamp': 1700000000,
    'gaps_discovered': 25,
    'gaps_resolved': 18,
    'active_gaps': 7,
    'average_resolution_time': 180.5,  # seconds
    'boredom_triggers': 3,
    'knowledge_created': 18,
    'strategies_evolved': 5,
    'gap_topics': ['npm', 'webpack', 'CDP', 'SSE', ...]
}
```

### Dashboard Generation

```python
# Generate comprehensive dashboard
dashboard = await curiosity_metrics.generate_dashboard()

{
    'summary': {
        'gaps_discovered': 25,
        'gaps_resolved': 18,
        'active_gaps': 7,
        'resolution_rate': 72.0,  # percentage
        'learning_velocity': 3.0,  # gaps/hour
        'boredom_triggers': 3,
        'knowledge_created': 18,
        'strategies_evolved': 5
    },
    'trends': {
        'gaps_trend': +2,  # vs last snapshot
        'resolution_trend': +3,
        'trend_direction': 'up'
    },
    'topics': {
        'trending': [
            ('npm', 8),
            ('webpack', 5),
            ('CDP', 3)
        ],
        'distribution': {
            'npm': 8,
            'webpack': 5,
            'CDP': 3,
            'SSE': 2
        }
    },
    'performance': {
        'average_resolution_time': 180.5,
        'active_gaps': 7,
        'resolution_rate': 72.0
    },
    'alerts': [
        {
            'level': 'success',
            'type': 'learning_streak',
            'message': 'Great learning streak! 3 gaps resolved in the last hour',
            'suggestion': 'Keep up the good work!'
        }
    ]
}
```

### Metrics Analysis

**Trending Topics (Last 24 hours):**
```python
trending = await curiosity_metrics.get_trending_topics(hours=24)
# [('npm', 8), ('webpack', 5), ('CDP', 3)]
```

**Resolution Rate:**
```python
rate = await curiosity_metrics.get_resolution_rate(hours=24)
# 72.0  (18 resolved / 25 discovered * 100)
```

**Learning Velocity:**
```python
velocity = await curiosity_metrics.get_learning_velocity(hours=6)
# 3.0  (18 gaps resolved / 6 hours = 3 gaps/hour)
```

### Automatic Alerts

**Alert Types:**

1. **High Active Gaps** (Warning)
   ```
   "High number of active knowledge gaps: 15"
   Suggestion: "Consider prioritizing gap investigations"
   ```

2. **Low Resolution Rate** (Warning)
   ```
   "Low gap resolution rate: 25.0%"
   Suggestion: "Investigation strategies may need adjustment"
   ```

3. **Slow Resolution** (Info)
   ```
   "Average resolution time is high: 3600s"
   Suggestion: "Consider simplifying investigation plans"
   ```

4. **High Boredom** (Info)
   ```
   "Many boredom triggers: 8"
   Suggestion: "Agent may need more engaging tasks"
   ```

5. **Learning Streak** (Success)
   ```
   "Great learning streak! 5 gaps resolved in the last hour"
   Suggestion: "Keep up the good work!"
   ```

### Metrics Collection

```python
# Start automatic collection (every 5 minutes)
await curiosity_metrics.start_metrics_collection()

# Metrics are automatically:
# - Snapshotted every 5 minutes
# - Stored for last 24 hours
# - Used for trend analysis
# - Trigger alerts when thresholds met
```

---

## API Interface

### Write Operations (from Other Agents)

```python
# Record task start
learning_agent.record_task_start(
    agent_name="OpenManus",
    task_name="Research MCP servers",
    metadata={"query": "Build an MCP server"}
)

# Record action
learning_agent.record_action(
    action_name="web_search",
    params={"query": "MCP server tutorial"},
    task_id=task_id,
    strategy_used="Use specific technical terms"
)

# Record failure
learning_agent.record_failure(
    reason="Duplicate search prevented",
    significance="Medium",
    caused_by_action=action_id,
    task_id=task_id
)

# Record lesson
learning_agent.create_lesson(
    name="After search, click results instead of searching again",
    learned_from_failure=failure_id
)

# Evolve strategy
learning_agent.evolve_strategy(
    old_strategy="Search repeatedly",
    new_strategy="Search once, then explore results",
    informed_by_lesson=lesson_id,
    priority=10
)

# Record success
learning_agent.record_success(
    task_id=task_id,
    metrics={"evidence_count": 12, "duration": 180}
)
```

### Read Operations (by Other Agents)

```python
# Get active strategies
strategies = learning_agent.get_active_strategies(
    agent="OpenManus",
    context="web_search"
)

# Get recent lessons
lessons = learning_agent.get_recent_lessons(
    agent="OpenManus",
    days=7
)

# Get knowledge gaps
gaps = learning_agent.get_priority_knowledge_gaps(
    limit=5
)

# Get effectiveness analysis
effectiveness = learning_agent.analyze_strategy_effectiveness(
    strategy_name="Check disabled properties before clicking",
    time_window_days=30
)

# Get improvement trends
trends = learning_agent.get_improvement_trends(
    agent="MetaGPT",
    metric="build_duration",
    time_window_days=90
)
```

---

## Performance Metrics

### Self-Awareness Metrics

```cypher
// Total tasks tracked
MATCH (t:Task)
RETURN count(t) as total_tasks

// Learning loop closure rate
MATCH (f:Failure)
OPTIONAL MATCH (f)-[:LEARNED_FROM]-(l:Lesson)
OPTIONAL MATCH (l)-[:INFORMED_BY]-(s:Strategy)
WITH count(f) as total_failures,
     count(DISTINCT l) as lessons_learned,
     count(DISTINCT s) as strategies_created
RETURN (lessons_learned * 1.0 / total_failures) as lesson_extraction_rate,
       (strategies_created * 1.0 / lessons_learned) as strategy_creation_rate

// Knowledge gap resolution rate
MATCH (g:KnowledgeGap)
WHERE g.status = 'Resolved'
WITH count(g) as resolved_gaps
MATCH (all_gaps:KnowledgeGap)
WITH resolved_gaps, count(all_gaps) as total_gaps
RETURN (resolved_gaps * 1.0 / total_gaps) as gap_resolution_rate
```

---

## Future Enhancements

### Planned Improvements

1. **Predictive Failure Prevention**: Warn agents before they make known mistakes
2. **Cross-Agent Learning**: Share lessons between agents
3. **Automated Experimentation**: Test alternative strategies automatically
4. **Emotional Intelligence**: Track user satisfaction and adjust accordingly
5. **Meta-Learning**: Learn how to learn better (optimize learning parameters)

---

## Status: PRODUCTION READY ✅

**Current Version:** 2.0  
**Last Updated:** 2025-01-20  
**Maintainer:** thedoc  
**Dependencies:** Neo4j Database, All other agents (Researcher, Data Analyst, Builder)
