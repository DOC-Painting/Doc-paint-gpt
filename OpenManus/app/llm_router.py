"""
Multi-Model LLM Router for OpenManus
Routes requests to specialized models based on task type
"""
import yaml
import os
from openai import AsyncOpenAI
from typing import Literal

# Load config
config_path = os.path.join(os.path.dirname(__file__), "../../config/config2.yaml")
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize all three LLM clients
deepseek_client = AsyncOpenAI(
    base_url=config['llm']['base_url'],
    api_key=config['llm']['api_key'],
    timeout=config['llm']['timeout']
)

terminal_client = AsyncOpenAI(
    base_url=config['terminal_llm']['base_url'],
    api_key=config['terminal_llm']['api_key'],
    timeout=config['terminal_llm']['timeout']
)

code_client = AsyncOpenAI(
    base_url=config['code_llm']['base_url'],
    api_key=config['code_llm']['api_key'],
    timeout=config['code_llm']['timeout']
)

vision_client = AsyncOpenAI(
    base_url=config['vision_llm']['base_url'],
    api_key=config['vision_llm']['api_key'],
    timeout=config['vision_llm']['timeout']
)

DEEPSEEK_MODEL = config['llm']['model']
TERMINAL_MODEL = config['terminal_llm']['model']
CODE_MODEL = config['code_llm']['model']
VISION_MODEL = config['vision_llm']['model']


async def route_llm_call(
    prompt: str,
    task_type: Literal['planning', 'terminal', 'code', 'general'] = 'general',
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> str:
    """
    Route LLM call to appropriate model based on task type
    
    Args:
        prompt: The prompt to send
        task_type: Type of task (planning, terminal, code, general)
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        
    Returns:
        Generated text response
    """
    
    # Route based on task type
    if task_type == 'terminal':
        # Use Linux-Buster for terminal commands
        client = terminal_client
        model = TERMINAL_MODEL
        system_prompt = "You are a Linux expert. Generate precise bash commands. Output ONLY the command, no explanations."
    elif task_type == 'code':
        # Use Qwen3-Coder for code generation and review
        client = code_client
        model = CODE_MODEL
        system_prompt = "You are an expert programmer. Write clean, efficient, well-documented code following best practices."
    else:
        # Use DeepSeek for planning, architecture, general tasks
        client = deepseek_client
        model = DEEPSEEK_MODEL
        system_prompt = "You are an AI assistant specialized in software development and system design."
    
    # Make API call
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=temperature,
        max_tokens=max_tokens
    )
    
    return response.choices[0].message.content


async def parallel_llm_calls(*tasks):
    """
    Execute multiple LLM calls in parallel
    
    Args:
        *tasks: Tuples of (prompt, task_type, temperature, max_tokens)
        
    Returns:
        List of responses in same order as tasks
    """
    import asyncio
    
    calls = [
        route_llm_call(
            prompt=task[0],
            task_type=task[1] if len(task) > 1 else 'general',
            temperature=task[2] if len(task) > 2 else 0.7,
            max_tokens=task[3] if len(task) > 3 else 2000
        )
        for task in tasks
    ]
    
    return await asyncio.gather(*calls)


# Example usage:
"""
# Single call
command = await route_llm_call(
    "List all Python files in current directory",
    task_type='terminal'
)

# Parallel calls
prd, architecture, commands = await parallel_llm_calls(
    ("Generate PRD for web app", 'planning'),
    ("Design system architecture", 'planning'),  
    ("Setup project structure", 'terminal')
)
"""
