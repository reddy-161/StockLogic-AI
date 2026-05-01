"""
StockLogic AI Setup Script
Automated setup for the complete inventory rule retrieval system
"""

import subprocess
import sys
import os
import shutil

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed successfully")
            return True
        else:
            print(f"❌ {description} failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ {description} crashed: {str(e)}")
        return False

def check_python_version():
    """Check Python version compatibility"""
    print("🐍 Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is too old. Need 3.8+")
        return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    directories = ["data/docs", "vector_db", "static", "templates"]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created {directory}/")
    
    return True

def install_dependencies():
    """Install required Python packages"""
    print("\n📦 Installing dependencies...")
    
    packages = [
        "fastapi>=0.116.0",
        "uvicorn[standard]>=0.30.6", 
        "pydantic>=2.11.0",
        "pydantic-settings>=2.8.0",
        "chromadb>=1.5.8",
        "sentence-transformers>=2.2.2",
        "pandas>=2.0.0",
        "python-dotenv>=1.0.1",
        "openai>=1.3.0",
        "markdown>=3.7",
        "aiofiles>=23.0.0",
        "jinja2>=3.0.0"
    ]
    
    for package in packages:
        if not run_command(f"pip install {package}", f"Installing {package}"):
            return False
    
    return True

def setup_environment():
    """Setup environment configuration"""
    print("\n⚙️ Setting up environment...")
    
    # Copy .env.example to .env if it doesn't exist
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            shutil.copy(".env.example", ".env")
            print("✅ Created .env from .env.example")
            print("📝 Edit .env to add your OpenAI API key (optional)")
        else:
            print("⚠️ .env.example not found")
    else:
        print("✅ .env already exists")
    
    return True

def run_ingestion():
    """Run document ingestion"""
    print("\n📚 Running document ingestion...")
    
    if not run_command("python ingest.py", "Document ingestion"):
        print("⚠️ Ingestion failed, but you can run it later with: python ingest.py")
        return False
    
    return True

def run_tests():
    """Run system tests"""
    print("\n🧪 Running system tests...")
    
    return run_command("python test_system.py", "System tests")

def main():
    """Main setup function"""
    print("🚀 StockLogic AI Setup")
    print("=" * 50)
    
    steps = [
        ("Python Version Check", check_python_version),
        ("Create Directories", create_directories),
        ("Install Dependencies", install_dependencies),
        ("Setup Environment", setup_environment),
        ("Run Ingestion", run_ingestion),
        ("Run Tests", run_tests)
    ]
    
    completed = []
    failed = []
    
    for step_name, step_func in steps:
        try:
            if step_func():
                completed.append(step_name)
            else:
                failed.append(step_name)
        except Exception as e:
            print(f"❌ {step_name} crashed: {str(e)}")
            failed.append(step_name)
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 Setup Summary")
    print("=" * 50)
    
    for step in completed:
        print(f"✅ {step}")
    
    for step in failed:
        print(f"❌ {step}")
    
    print("=" * 50)
    print(f"Completed: {len(completed)}/{len(steps)} steps")
    
    if len(failed) == 0:
        print("\n🎉 Setup completed successfully!")
        print("\n📖 Next Steps:")
        print("1. Start the server: python main.py")
        print("2. Open browser: http://localhost:8000")
        print("3. Try asking inventory questions")
        print("\n💡 Optional: Add your OpenAI API key to .env for better responses")
    else:
        print(f"\n⚠️ {len(failed)} steps failed. Check the errors above.")
        print("You can still try running the system, but some features may not work.")
    
    return len(failed) == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
