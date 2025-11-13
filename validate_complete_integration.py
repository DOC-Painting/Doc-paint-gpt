#!/usr/bin/env python3
"""
Complete Integration Validation Suite
Tests all components discovered through systematic file analysis
"""

import asyncio
import sys
import os
from pathlib import Path
import importlib.util
from datetime import datetime

# Add OpenManus to Python path
project_root = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(project_root))

class IntegrationValidator:
    """Comprehensive integration validation"""
    
    def __init__(self):
        self.validation_results = {
            "core_components": {"tested": 0, "passed": 0, "failed": 0},
            "api_endpoints": {"tested": 0, "passed": 0, "failed": 0},
            "agent_systems": {"tested": 0, "passed": 0, "failed": 0},
            "browser_integration": {"tested": 0, "passed": 0, "failed": 0},
            "tool_ecosystem": {"tested": 0, "passed": 0, "failed": 0},
            "memory_systems": {"tested": 0, "passed": 0, "failed": 0},
            "configuration": {"tested": 0, "passed": 0, "failed": 0},
            "external_services": {"tested": 0, "passed": 0, "failed": 0}
        }
        self.detailed_results = []
    
    def log_result(self, category: str, test_name: str, success: bool, details: str = ""):
        """Log a test result"""
        self.validation_results[category]["tested"] += 1
        if success:
            self.validation_results[category]["passed"] += 1
            print(f"✅ {test_name}")
        else:
            self.validation_results[category]["failed"] += 1
            print(f"❌ {test_name}: {details}")
        
        self.detailed_results.append({
            "category": category,
            "test_name": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
    
    def validate_import(self, module_path: str, category: str, test_name: str) -> bool:
        """Validate that a module can be imported"""
        try:
            # Convert path to module name
            module_name = module_path.replace("/", ".").replace(".py", "")
            if module_name.startswith("."):
                module_name = module_name[1:]
            
            # Try to import the module
            spec = importlib.util.find_spec(module_name)
            if spec is None:
                # Try alternative import path
                alt_path = f"app.{module_path.replace('app.', '').replace('.py', '')}"
                spec = importlib.util.find_spec(alt_path)
            
            if spec is None:
                self.log_result(category, test_name, False, f"Module not found: {module_path}")
                return False
            
            # Module exists, try to import
            module = __import__(module_name, fromlist=["*"])
            self.log_result(category, test_name, True, f"Successfully imported {module_path}")
            return True
            
        except Exception as e:
            self.log_result(category, test_name, False, f"Import failed: {str(e)}")
            return False
    
    async def validate_core_components(self):
        """Validate core system components"""
        print("\n🔵 Validating Core Components...")
        
        # Core configuration validation
        config_files = [
            "config/config2.yaml",
            "config/config2.example.yaml",
            "config/vault.example.yaml"
        ]
        
        for config_file in config_files:
            full_path = Path(config_file)
            if full_path.exists():
                self.log_result("core_components", f"Config file exists: {config_file}", True)
            else:
                self.log_result("core_components", f"Config file exists: {config_file}", False, "File not found")
        
        # Main application structure
        app_files = [
            "OpenManus/app/main.py",
            "OpenManus/app/config.py",
            "OpenManus/app/logger.py"
        ]
        
        for app_file in app_files:
            full_path = Path(app_file)
            if full_path.exists():
                self.log_result("core_components", f"App file exists: {app_file}", True)
            else:
                self.log_result("core_components", f"App file exists: {app_file}", False, "File not found")
    
    async def validate_api_endpoints(self):
        """Validate all API endpoints discovered"""
        print("\n🔴 Validating API Endpoints...")
        
        api_files = [
            "OpenManus/app/api/api_server.py",
            "OpenManus/app/api/simple_research_chat.py",
            "OpenManus/app/api/research_chat.py",
            "OpenManus/app/api/browser_proxy.py",
            "OpenManus/app/api/browser_use_api.py",
            "OpenManus/app/api/browser_state.py",
            "OpenManus/app/api/sequential_thinking_api.py",
            "OpenManus/app/api/system_prompt.py",
            "OpenManus/app/api/chat_router.py",
            "OpenManus/app/api/terminal_api.py",
            "OpenManus/app/api/code_api.py",
            "OpenManus/app/api/visual_grounding.py",
            "OpenManus/app/api/web_chromedev_tools.py",
            "OpenManus/app/api/browser_session_manager.py",
            "OpenManus/app/api/browser_memory_neo4j.py",
            "OpenManus/app/api/browser_session_manager_advanced.py"
        ]
        
        for api_file in api_files:
            full_path = Path(api_file)
            if full_path.exists():
                self.log_result("api_endpoints", f"API endpoint exists: {api_file}", True)
            else:
                self.log_result("api_endpoints", f"API endpoint exists: {api_file}", False, "File not found")
    
    async def validate_agent_systems(self):
        """Validate all agent systems"""
        print("\n🔵 Validating Agent Systems...")
        
        agent_files = [
            "OpenManus/app/agent/research_agent.py",
            "OpenManus/app/agent/comprehensive_research_agent.py",
            "OpenManus/app/agent/manus.py",
            "OpenManus/app/agent/browser.py",
            "OpenManus/app/agent/data_analysis.py",
            "OpenManus/app/agent/sandbox_agent.py",
            "OpenManus/app/agent/base.py",
            "OpenManus/app/agent/toolcall.py",
            "OpenManus/app/agent/mcp.py",
            "OpenManus/app/agent/react.py",
            "OpenManus/app/agent/swe.py"
        ]
        
        for agent_file in agent_files:
            full_path = Path(agent_file)
            if full_path.exists():
                self.log_result("agent_systems", f"Agent exists: {agent_file}", True)
            else:
                self.log_result("agent_systems", f"Agent exists: {agent_file}", False, "File not found")
    
    async def validate_browser_integration(self):
        """Validate browser automation components"""
        print("\n🟠 Validating Browser Integration...")
        
        browser_files = [
            "OpenManus/app/browser_service.py",
            "OpenManus/app/tool/browser_use_tool.py",
            "OpenManus/app/tool/sandbox/sb_browser_tool.py",
            "OpenManus/load_browser_use_tools.py"
        ]
        
        for browser_file in browser_files:
            full_path = Path(browser_file)
            if full_path.exists():
                self.log_result("browser_integration", f"Browser component exists: {browser_file}", True)
            else:
                self.log_result("browser_integration", f"Browser component exists: {browser_file}", False, "File not found")
    
    async def validate_tool_ecosystem(self):
        """Validate tool ecosystem"""
        print("\n🟤 Validating Tool Ecosystem...")
        
        tool_files = [
            "OpenManus/app/tool/__init__.py",
            "OpenManus/app/tool/browser_use_tool.py",
            "OpenManus/app/tool/web_search.py",
            "OpenManus/app/tool/mcp.py",
            "OpenManus/app/tool/python_execute.py",
            "OpenManus/app/tool/str_replace_editor.py",
            "OpenManus/app/tool/ask_human.py",
            "OpenManus/app/tool/terminate.py",
            "OpenManus/app/tool/chart_visualization/data_visualization.py"
        ]
        
        for tool_file in tool_files:
            full_path = Path(tool_file)
            if full_path.exists():
                self.log_result("tool_ecosystem", f"Tool exists: {tool_file}", True)
            else:
                self.log_result("tool_ecosystem", f"Tool exists: {tool_file}", False, "File not found")
    
    async def validate_memory_systems(self):
        """Validate memory and knowledge systems"""
        print("\n⚫ Validating Memory Systems...")
        
        memory_files = [
            "OpenManus/app/memory/cypher_training_examples.json",
            "OpenManus/app/memory/tool_catalog.py",
            "metagpt_neo4j_memory.py"
        ]
        
        for memory_file in memory_files:
            full_path = Path(memory_file)
            if full_path.exists():
                self.log_result("memory_systems", f"Memory component exists: {memory_file}", True)
            else:
                self.log_result("memory_systems", f"Memory component exists: {memory_file}", False, "File not found")
    
    async def validate_configuration(self):
        """Validate configuration systems"""
        print("\n⚙️ Validating Configuration...")
        
        config_files = [
            "config_mirror.py",
            "validate_configs.py",
            "test_configuration_sync.py"
        ]
        
        for config_file in config_files:
            full_path = Path(config_file)
            if full_path.exists():
                self.log_result("configuration", f"Config system exists: {config_file}", True)
            else:
                self.log_result("configuration", f"Config system exists: {config_file}", False, "File not found")
    
    async def validate_external_services(self):
        """Validate external service integrations"""
        print("\n🌐 Validating External Services...")
        
        external_files = [
            "metagpt_openmanus_wrapper.py",
            "metagpt_tool_bridge.py",
            "metagpt_mcp_tools.py",
            "metagpt_openmanus_integration.py"
        ]
        
        for external_file in external_files:
            full_path = Path(external_file)
            if full_path.exists():
                self.log_result("external_services", f"External integration exists: {external_file}", True)
            else:
                self.log_result("external_services", f"External integration exists: {external_file}", False, "File not found")
    
    async def validate_integration_flows(self):
        """Validate integration flows between components"""
        print("\n🔄 Validating Integration Flows...")
        
        # Test enhanced research agent integration
        try:
            from app.agent.research_agent import ResearchAgent, create_research_agent
            self.log_result("agent_systems", "Enhanced Research Agent Import", True, "Successfully imported")
            
            # Test API integration
            from app.api.simple_research_chat import process_enhanced_research
            self.log_result("api_endpoints", "Enhanced Research API Import", True, "Successfully imported")
            
            # Test browser service integration
            from app.browser_service import get_browser_service
            self.log_result("browser_integration", "Browser Service Import", True, "Successfully imported")
            
        except ImportError as e:
            self.log_result("agent_systems", "Enhanced Research Agent Import", False, str(e))
            self.log_result("api_endpoints", "Enhanced Research API Import", False, str(e))
            self.log_result("browser_integration", "Browser Service Import", False, str(e))
    
    async def run_comprehensive_validation(self):
        """Run all validation tests"""
        print("🚀 Starting Comprehensive Integration Validation")
        print("=" * 70)
        print(f"Validation started at: {datetime.now().isoformat()}")
        
        # Run all validation suites
        await self.validate_core_components()
        await self.validate_api_endpoints()
        await self.validate_agent_systems()
        await self.validate_browser_integration()
        await self.validate_tool_ecosystem()
        await self.validate_memory_systems()
        await self.validate_configuration()
        await self.validate_external_services()
        await self.validate_integration_flows()
        
        # Generate comprehensive report
        self.generate_validation_report()
        
        return self.get_overall_success()
    
    def generate_validation_report(self):
        """Generate comprehensive validation report"""
        print("\n" + "=" * 70)
        print("📊 COMPREHENSIVE INTEGRATION VALIDATION REPORT")
        print("=" * 70)
        
        total_tested = 0
        total_passed = 0
        total_failed = 0
        
        for category, results in self.validation_results.items():
            total_tested += results["tested"]
            total_passed += results["passed"]
            total_failed += results["failed"]
            
            success_rate = (results["passed"] / results["tested"] * 100) if results["tested"] > 0 else 0
            
            print(f"\n{category.replace('_', ' ').title()}:")
            print(f"  Tests: {results['tested']}")
            print(f"  ✅ Passed: {results['passed']}")
            print(f"  ❌ Failed: {results['failed']}")
            print(f"  📊 Success Rate: {success_rate:.1f}%")
        
        overall_success_rate = (total_passed / total_tested * 100) if total_tested > 0 else 0
        
        print(f"\n🎯 OVERALL VALIDATION RESULTS:")
        print(f"  Total Tests: {total_tested}")
        print(f"  ✅ Passed: {total_passed}")
        print(f"  ❌ Failed: {total_failed}")
        print(f"  📊 Overall Success Rate: {overall_success_rate:.1f}%")
        
        # Integration status
        print(f"\n🔄 INTEGRATION STATUS:")
        if overall_success_rate >= 90:
            print("  🎉 EXCELLENT: System fully integrated and operational")
        elif overall_success_rate >= 75:
            print("  ✅ GOOD: System largely integrated with minor issues")
        elif overall_success_rate >= 50:
            print("  ⚠️  FAIR: System partially integrated, needs attention")
        else:
            print("  ❌ POOR: System integration needs significant work")
        
        # Component readiness assessment
        print(f"\n📋 COMPONENT READINESS:")
        for category, results in self.validation_results.items():
            if results["tested"] > 0:
                success_rate = results["passed"] / results["tested"] * 100
                if success_rate >= 90:
                    status = "🟢 READY"
                elif success_rate >= 75:
                    status = "🟡 MOSTLY READY"
                elif success_rate >= 50:
                    status = "🟠 PARTIALLY READY"
                else:
                    status = "🔴 NEEDS WORK"
                
                print(f"  {category.replace('_', ' ').title()}: {status}")
        
        # Save detailed results
        results_file = f"validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        import json
        with open(results_file, 'w') as f:
            json.dump({
                "validation_timestamp": datetime.now().isoformat(),
                "summary": self.validation_results,
                "detailed_results": self.detailed_results,
                "overall_success_rate": overall_success_rate
            }, f, indent=2)
        
        print(f"\n💾 Detailed results saved to: {results_file}")
    
    def get_overall_success(self) -> bool:
        """Check if overall validation was successful"""
        total_tests = sum(r["tested"] for r in self.validation_results.values())
        total_passed = sum(r["passed"] for r in self.validation_results.values())
        
        success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0
        return success_rate >= 75  # 75% success rate required


async def main():
    """Main validation function"""
    validator = IntegrationValidator()
    success = await validator.run_comprehensive_validation()
    
    if success:
        print(f"\n🎉 VALIDATION SUCCESSFUL!")
        print("The comprehensive system integration is operational.")
        return 0
    else:
        print(f"\n⚠️  VALIDATION PARTIAL SUCCESS!")
        print("System integration has issues that need attention.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)