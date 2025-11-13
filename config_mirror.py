#!/usr/bin/env python3
"""
Configuration Mirror for MetaGPT + OpenManus Integration
Automatically synchronizes LLM configurations between both systems
"""

import yaml
import toml
import asyncio
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import signal
import sys


class ConfigMirror:
    """
    Bidirectional configuration mirror between MetaGPT and OpenManus
    
    Ensures both systems always use the same LLM configuration:
    - Global LLM (deepseek-chat)
    - Vision LLM (qwen3-vl:4b)  
    - Embedding Model (nomic-embed-text:v1.5 768D)
    """
    
    def __init__(self):
        self.metagpt_config_path = Path("config/config2.yaml")
        self.openmanus_config_path = Path("OpenManus/config/config.toml")
        self.mirror_log = Path("config_mirror.log")
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.mirror_log),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger("ConfigMirror")
        
        self.running = True
        
    def load_metagpt_config(self) -> Dict[str, Any]:
        """Load MetaGPT YAML configuration"""
        try:
            with open(self.metagpt_config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            self.logger.error(f"Failed to load MetaGPT config: {e}")
            return {}
    
    def load_openmanus_config(self) -> Dict[str, Any]:
        """Load OpenManus TOML configuration"""
        try:
            with open(self.openmanus_config_path, 'rb') as f:
                return toml.load(f)
        except Exception as e:
            self.logger.error(f"Failed to load OpenManus config: {e}")
            return {}
    
    def save_metagpt_config(self, config: Dict[str, Any]):
        """Save MetaGPT YAML configuration"""
        try:
            with open(self.metagpt_config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, indent=2)
            self.logger.info("✅ Saved MetaGPT configuration")
        except Exception as e:
            self.logger.error(f"Failed to save MetaGPT config: {e}")
    
    def save_openmanus_config(self, config: Dict[str, Any]):
        """Save OpenManus TOML configuration"""
        try:
            with open(self.openmanus_config_path, 'w') as f:
                toml.dump(config, f)
            self.logger.info("✅ Saved OpenManus configuration")
        except Exception as e:
            self.logger.error(f"Failed to save OpenManus config: {e}")
    
    def get_mirror_config(self) -> Dict[str, Any]:
        """Get the canonical configuration that both systems should mirror"""
        return {
            "global_llm": {
                "api_type": "openai",
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/v1",
                "api_key": "sk-a1911bb9d4304b23ae662068941168c1",
                "timeout": 120
            },
            "vision_llm": {
                "api_type": "ollama",
                "model": "qwen3-vl:4b",
                "base_url": "http://localhost:11434/v1",
                "api_key": "ollama",
                "timeout": 45
            },
            "embedding": {
                "api_type": "ollama",
                "model": "nomic-embed-text:v1.5",
                "base_url": "http://localhost:11434/v1",
                "api_key": "ollama",
                "dimensions": 768,
                "embed_batch_size": 100
            }
        }
    
    def sync_metagpt_from_openmanus(self):
        """Sync MetaGPT config from OpenManus config"""
        try:
            openmanus_config = self.load_openmanus_config()
            if not openmanus_config:
                return False
                
            metagpt_config = self.load_metagpt_config()
            
            # Sync global LLM from OpenManus
            if "llm" in openmanus_config and "default" in openmanus_config["llm"]:
                default_llm = openmanus_config["llm"]["default"]
                if not metagpt_config.get("llm"):
                    metagpt_config["llm"] = {}
                
                metagpt_config["llm"]["api_type"] = default_llm.get("api_type", "openai")
                metagpt_config["llm"]["model"] = default_llm.get("model", "deepseek-chat")
                metagpt_config["llm"]["base_url"] = default_llm.get("base_url", "https://api.deepseek.com/v1")
                metagpt_config["llm"]["api_key"] = default_llm.get("api_key", "")
                metagpt_config["llm"]["timeout"] = default_llm.get("timeout", 120)
                
                self.logger.info(f"🔄 Synced MetaGPT global LLM: {default_llm.get('model')}")
            
            # Sync vision LLM from OpenManus
            if "llm" in openmanus_config and "vision" in openmanus_config["llm"]:
                vision_llm = openmanus_config["llm"]["vision"]
                metagpt_config["vision_llm"] = {
                    "api_type": vision_llm.get("api_type", "ollama"),
                    "model": vision_llm.get("model", "qwen3-vl:4b"),
                    "base_url": vision_llm.get("base_url", "http://localhost:11434/v1"),
                    "api_key": vision_llm.get("api_key", "ollama"),
                    "timeout": vision_llm.get("timeout", 45)
                }
                self.logger.info(f"🔄 Synced MetaGPT vision LLM: {vision_llm.get('model')}")
            
            # Always ensure embedding config
            mirror_config = self.get_mirror_config()
            metagpt_config["embedding"] = mirror_config["embedding"]
            metagpt_config["embedding"]["model"] = "nomic-embed-text:v1.5"
            metagpt_config["embedding"]["dimensions"] = 768
            
            self.save_metagpt_config(metagpt_config)
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to sync MetaGPT from OpenManus: {e}")
            return False
    
    def sync_openmanus_from_metagpt(self):
        """Sync OpenManus config from MetaGPT config"""
        try:
            metagpt_config = self.load_metagpt_config()
            if not metagpt_config:
                return False
                
            openmanus_config = self.load_openmanus_config()
            
            # Sync global LLM from MetaGPT
            if "llm" in metagpt_config:
                global_llm = metagpt_config["llm"]
                if not openmanus_config.get("llm"):
                    openmanus_config["llm"] = {}
                
                openmanus_config["llm"]["default"] = {
                    "model": global_llm.get("model", "deepseek-chat"),
                    "base_url": global_llm.get("base_url", "https://api.deepseek.com/v1"),
                    "api_key": global_llm.get("api_key", ""),
                    "max_tokens": global_llm.get("max_tokens", 4096),
                    "temperature": global_llm.get("temperature", 0.7),
                    "timeout": global_llm.get("timeout", 120.0)
                }
                
                self.logger.info(f"🔄 Synced OpenManus global LLM: {global_llm.get('model')}")
            
            # Sync vision LLM from MetaGPT
            if "vision_llm" in metagpt_config:
                vision_llm = metagpt_config["vision_llm"]
                if not openmanus_config.get("llm"):
                    openmanus_config["llm"] = {}
                
                openmanus_config["llm"]["vision"] = {
                    "api_type": vision_llm.get("api_type", "ollama"),
                    "model": vision_llm.get("model", "qwen3-vl:4b"),
                    "base_url": vision_llm.get("base_url", "http://localhost:11434/v1"),
                    "api_key": vision_llm.get("api_key", "ollama"),
                    "max_tokens": vision_llm.get("max_tokens", 4096),
                    "temperature": vision_llm.get("temperature", 0.0),
                    "timeout": vision_llm.get("timeout", 45.0)
                }
                
                self.logger.info(f"🔄 Synced OpenManus vision LLM: {vision_llm.get('model')}")
            
            self.save_openmanus_config(openmanus_config)
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to sync OpenManus from MetaGPT: {e}")
            return False
    
    def apply_canonical_config(self):
        """Apply the canonical configuration to both systems"""
        try:
            mirror_config = self.get_mirror_config()
            
            # Apply to MetaGPT
            metagpt_config = self.load_metagpt_config()
            metagpt_config["llm"] = {
                "api_type": mirror_config["global_llm"]["api_type"],
                "model": mirror_config["global_llm"]["model"],
                "base_url": mirror_config["global_llm"]["base_url"],
                "api_key": mirror_config["global_llm"]["api_key"],
                "timeout": mirror_config["global_llm"]["timeout"]
            }
            metagpt_config["vision_llm"] = mirror_config["vision_llm"]
            metagpt_config["embedding"] = mirror_config["embedding"]
            
            self.save_metagpt_config(metagpt_config)
            
            # Apply to OpenManus
            openmanus_config = self.load_openmanus_config()
            openmanus_config["llm"] = {
                "default": {
                    "model": mirror_config["global_llm"]["model"],
                    "base_url": mirror_config["global_llm"]["base_url"],
                    "api_key": mirror_config["global_llm"]["api_key"],
                    "max_tokens": 4096,
                    "temperature": 0.7,
                    "timeout": 120.0
                },
                "vision": {
                    "api_type": "ollama",
                    "model": "qwen3-vl:4b",
                    "base_url": "http://localhost:11434/v1",
                    "api_key": "ollama",
                    "max_tokens": 4096,
                    "temperature": 0.0,
                    "timeout": 45.0
                }
            }
            
            self.save_openmanus_config(openmanus_config)
            
            self.logger.info("🎯 Applied canonical configuration to both systems")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to apply canonical config: {e}")
            return False
    
    def validate_configs(self):
        """Validate that both configurations are correct"""
        metagpt_config = self.load_metagpt_config()
        openmanus_config = self.load_openmanus_config()
        
        issues = []
        
        # Check MetaGPT
        if metagpt_config.get("llm", {}).get("model") != "deepseek-chat":
            issues.append("MetaGPT global LLM not set to deepseek-chat")
        
        if metagpt_config.get("vision_llm", {}).get("model") != "qwen3-vl:4b":
            issues.append("MetaGPT vision LLM not set to qwen3-vl:4b")
            
        if metagpt_config.get("embedding", {}).get("model") != "nomic-embed-text:v1.5":
            issues.append("MetaGPT embedding not set to nomic-embed-text:v1.5")
        
        # Check OpenManus
        if openmanus_config.get("llm", {}).get("default", {}).get("model") != "deepseek-chat":
            issues.append("OpenManus global LLM not set to deepseek-chat")
            
        if openmanus_config.get("llm", {}).get("vision", {}).get("model") != "qwen3-vl:4b":
            issues.append("OpenManus vision LLM not set to qwen3-vl:4b")
        
        return issues
    
    def run_once(self):
        """Run configuration mirror once"""
        self.logger.info("🔄 Running configuration mirror...")
        
        issues = self.validate_configs()
        if issues:
            self.logger.warning(f"Configuration issues detected: {issues}")
            self.logger.info("🔧 Applying canonical configuration...")
            success = self.apply_canonical_config()
            if success:
                self.logger.info("✅ Configuration mirror completed successfully")
            else:
                self.logger.error("❌ Configuration mirror failed")
        else:
            self.logger.info("✅ Configurations are already synchronized")
        
        return len(issues) == 0
    
    async def run_continuous(self, check_interval: int = 30):
        """Run configuration mirror continuously"""
        self.logger.info(f"🔄 Starting continuous configuration mirror (checking every {check_interval}s)")
        
        while self.running:
            try:
                self.run_once()
                await asyncio.sleep(check_interval)
            except KeyboardInterrupt:
                self.logger.info("🛑 Received interrupt signal, stopping...")
                break
            except Exception as e:
                self.logger.error(f"❌ Error in continuous mirror: {e}")
                await asyncio.sleep(5)  # Short delay on error
    
    def stop(self):
        """Stop the continuous mirror"""
        self.running = False


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="MetaGPT + OpenManus Configuration Mirror")
    parser.add_argument("--mode", choices=["once", "continuous"], default="once",
                       help="Run once or continuously")
    parser.add_argument("--interval", type=int, default=30,
                       help="Check interval for continuous mode (seconds)")
    parser.add_argument("--canonical", action="store_true",
                       help="Apply canonical configuration and exit")
    
    args = parser.parse_args()
    
    mirror = ConfigMirror()
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        print("\n🛑 Stopping configuration mirror...")
        mirror.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    if args.canonical:
        print("🎯 Applying canonical configuration...")
        success = mirror.apply_canonical_config()
        print("✅ Canonical configuration applied!" if success else "❌ Failed to apply canonical configuration")
        return 0 if success else 1
    
    if args.mode == "once":
        success = mirror.run_once()
        return 0 if success else 1
    else:
        asyncio.run(mirror.run_continuous(args.interval))
        return 0


if __name__ == "__main__":
    sys.exit(main())