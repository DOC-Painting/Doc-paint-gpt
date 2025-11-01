#!/usr/bin/env python3
"""
System Readiness Checker for MetaGPT + OpenManus Integration
Verifies all services and dependencies are ready before starting
"""

import asyncio
import sys
from pathlib import Path
import subprocess
import requests
from loguru import logger

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "OpenManus"))


class SystemChecker:
    """Check if all required services are running and ready"""
    
    def __init__(self):
        self.checks_passed = []
        self.checks_failed = []
        
    def check_neo4j(self) -> bool:
        """Check if Neo4j is running (independently installed)"""
        logger.info("🔍 Checking Neo4j (independent local installation)...")
        try:
            response = requests.get("http://localhost:7475", timeout=5)
            if response.status_code in [200, 401]:  # 401 means auth required but server is up
                logger.success("✅ Neo4j is running on port 7475")
                return True
        except Exception as e:
            logger.error(f"❌ Neo4j not accessible: {e}")
            logger.info("   Start Neo4j manually: ~/neo4j-community-5.26.5/bin/neo4j start")
            return False
            
    def check_redis(self) -> bool:
        """Check if Redis is running"""
        logger.info("🔍 Checking Redis...")
        try:
            result = subprocess.run(
                ["redis-cli", "ping"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 and "PONG" in result.stdout:
                logger.success("✅ Redis is running on port 6379")
                return True
        except Exception as e:
            logger.error(f"❌ Redis not accessible: {e}")
            return False
            
    def check_ollama(self) -> bool:
        """Check if Ollama is running"""
        logger.info("🔍 Checking Ollama...")
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m["name"] for m in models]
                
                # Check for required models
                required_models = ["qwen3-vl:4b", "nomic-embed-text:v1.5"]
                missing = [m for m in required_models if not any(m in name for name in model_names)]
                
                if missing:
                    logger.warning(f"⚠️  Ollama running but missing models: {missing}")
                    logger.info(f"   Available models: {model_names}")
                else:
                    logger.success(f"✅ Ollama running with required models")
                return True
        except Exception as e:
            logger.error(f"❌ Ollama not accessible: {e}")
            return False
            
    def check_metagpt_config(self) -> bool:
        """Check if MetaGPT config exists"""
        logger.info("🔍 Checking MetaGPT config...")
        config_path = project_root / "config" / "config2.yaml"
        if config_path.exists():
            logger.success(f"✅ MetaGPT config found: {config_path}")
            return True
        else:
            logger.error(f"❌ MetaGPT config not found: {config_path}")
            return False
            
    def check_openmanus_config(self) -> bool:
        """Check if OpenManus config exists"""
        logger.info("🔍 Checking OpenManus config...")
        config_path = project_root / "OpenManus" / "config" / "config.toml"
        if config_path.exists():
            logger.success(f"✅ OpenManus config found: {config_path}")
            return True
        else:
            logger.error(f"❌ OpenManus config not found: {config_path}")
            return False
            
    def check_python_packages(self) -> bool:
        """Check if required Python packages are installed"""
        logger.info("🔍 Checking Python packages...")
        required_packages = [
            "metagpt",
            "openai",
            "neo4j",
            "redis",
            "loguru",
            "pydantic",
            "daytona",
        ]
        
        missing = []
        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                missing.append(package)
                
        if missing:
            logger.error(f"❌ Missing Python packages: {missing}")
            return False
        else:
            logger.success("✅ All required Python packages installed")
            return True
            
    async def check_mcp_server(self) -> bool:
        """Check if MCP server can be started"""
        logger.info("🔍 Checking MCP server...")
        try:
            # Try to import MCP components
            from app.tool.mcp import MCPClients
            logger.success("✅ MCP components available")
            return True
        except Exception as e:
            logger.error(f"❌ MCP components not available: {e}")
            return False
            
    async def run_all_checks(self) -> bool:
        """Run all system checks"""
        logger.info("=" * 60)
        logger.info("🚀 MetaGPT + OpenManus System Readiness Check")
        logger.info("=" * 60)
        
        checks = [
            ("Neo4j", self.check_neo4j),
            ("Redis", self.check_redis),
            ("Ollama", self.check_ollama),
            ("MetaGPT Config", self.check_metagpt_config),
            ("OpenManus Config", self.check_openmanus_config),
            ("Python Packages", self.check_python_packages),
            ("MCP Server", self.check_mcp_server),
        ]
        
        results = {}
        for name, check_func in checks:
            try:
                if asyncio.iscoroutinefunction(check_func):
                    result = await check_func()
                else:
                    result = check_func()
                results[name] = result
            except Exception as e:
                logger.error(f"❌ {name} check failed with exception: {e}")
                results[name] = False
                
        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("📊 System Readiness Summary")
        logger.info("=" * 60)
        
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        
        for name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"{status} - {name}")
            
        logger.info("=" * 60)
        logger.info(f"Result: {passed}/{total} checks passed")
        
        if passed == total:
            logger.success("\n🎉 System is READY! All checks passed.")
            logger.info("\nYou can now start the integrated system:")
            logger.info("  ./start_integrated_system.sh --mode=integrated")
            return True
        else:
            logger.error("\n⚠️  System is NOT READY. Please fix the failed checks.")
            logger.info("\nTo start services:")
            logger.info("  ./start_integrated_system.sh --mode=integrated")
            return False


async def main():
    """Main entry point"""
    checker = SystemChecker()
    ready = await checker.run_all_checks()
    sys.exit(0 if ready else 1)


if __name__ == "__main__":
    asyncio.run(main())
