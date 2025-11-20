#!/bin/bash

# Setup script for Fraud Detection Platform
# Google AI Agents Capstone Project

echo "========================================================================"
echo "  Real-Time Fraud Detection Platform - Setup"
echo "  Google AI Agents Capstone Project"
echo "========================================================================"
echo ""

# Check Python version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Found: Python $python_version"

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.9 or higher."
    exit 1
fi

# Create virtual environment (optional but recommended)
echo ""
echo "📦 Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "   ✅ Virtual environment created"
else
    echo "   ℹ️  Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "🔧 Activating virtual environment..."
source venv/bin/activate
echo "   ✅ Virtual environment activated"

# Upgrade pip
echo ""
echo "⬆️  Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
echo "   ✅ pip upgraded"

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip install -r requirements.txt
echo "   ✅ Dependencies installed"

# Create .env file if it doesn't exist
echo ""
echo "🔐 Setting up environment variables..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "   ✅ Created .env file from template"
    echo "   ⚠️  Please edit .env and add your GOOGLE_API_KEY"
else
    echo "   ℹ️  .env file already exists"
fi

# Generate test data
echo ""
echo "📊 Generating test data..."
python data/generate_test_data.py
echo "   ✅ Test data generated"

# Run a quick test
echo ""
echo "🧪 Running quick validation test..."
python -c "from main import FraudDetectionOrchestrator; print('✅ Import successful')"

echo ""
echo "========================================================================"
echo "  ✅ Setup Complete!"
echo "========================================================================"
echo ""
echo "Next steps:"
echo "  1. Edit .env file and add your GOOGLE_API_KEY (optional)"
echo "  2. Run the demo: python run_demo.py"
echo "  3. Run tests: python tests/test_fraud_scenarios.py"
echo ""
echo "To activate the virtual environment in future sessions:"
echo "  source venv/bin/activate"
echo ""
echo "========================================================================"
