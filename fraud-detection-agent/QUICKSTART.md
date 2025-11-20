# Quick Start Guide

Get the Fraud Detection Platform running in 5 minutes!

## 🚀 Super Quick Start (3 commands)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate test data
python data/generate_test_data.py

# 3. Run the demo
python run_demo.py
```

That's it! The system works without Gemini API (uses rule-based detection).

---

## 🎯 With Gemini AI (Recommended)

### Step 1: Get Google API Key
1. Go to https://makersuite.google.com/app/apikey
2. Create a new API key
3. Copy the key

### Step 2: Set Environment Variable

**Linux/Mac:**
```bash
export GOOGLE_API_KEY="your-key-here"
```

**Windows:**
```cmd
set GOOGLE_API_KEY=your-key-here
```

**Or create .env file:**
```bash
cp .env.example .env
# Edit .env and add your key
```

### Step 3: Run
```bash
python run_demo.py
```

---

## 📋 What You'll See

The demo runs 5 fraud scenarios:
1. ✅ **Legitimate Purchase** → APPROVED
2. 🚨 **Velocity Abuse** → DECLINED
3. 💰 **Amount Anomaly** → MANUAL_REVIEW
4. 🔐 **Account Takeover** → DECLINED
5. 💳 **Card Testing** → DECLINED

Each scenario shows:
- Real-time agent analysis
- Risk scores
- Final decision with explanation
- Processing time (~150ms average)

---

## 🧪 Run Full Tests

```bash
python tests/test_fraud_scenarios.py
```

Tests all 7 scenarios including:
- All 5 fraud patterns
- Legitimate transactions
- Feedback loop learning

---

## 📊 Generate More Test Data

```bash
python data/generate_test_data.py
```

Creates 50 transactions (45 legitimate, 5 fraud) in `data/test_transactions.json`

---

## 🔧 Automated Setup (Linux/Mac)

```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Create virtual environment
- Install dependencies
- Generate test data
- Validate installation

**Windows:**
```cmd
setup.bat
```

---

## 📖 For More Details

See [README.md](README.md) for:
- Complete architecture
- Deployment options
- Configuration settings
- API documentation

---

## ⚡ Common Commands

```bash
# Run demo
python run_demo.py

# Run tests
python tests/test_fraud_scenarios.py

# Generate data
python data/generate_test_data.py

# Use main orchestrator
python main.py
```

---

## 🆘 Troubleshooting

### "No module named 'google.generativeai'"
- **Solution**: The system works without it! Or install: `pip install google-generativeai`

### "GOOGLE_API_KEY not set"
- **Solution**: Either set the key OR ignore (system uses rule-based detection)

### Import errors
- **Solution**: Make sure you're in the `fraud-detection-agent/` directory
- Run: `pip install -r requirements.txt`

---

## 🎓 Understanding the Output

### Risk Scores (0.0 - 1.0)
- **0.0 - 0.3**: Low risk → APPROVE
- **0.3 - 0.7**: Medium risk → MANUAL_REVIEW
- **0.7 - 1.0**: High risk → DECLINE

### Agent Execution
1. **Parallel**: Velocity, Pattern, Device agents (run simultaneously)
2. **Sequential**: Risk Scoring → Decision Fusion

### Processing Time
- **Target**: <200ms per transaction
- **Actual**: ~150ms average (with parallel execution)

---

**Ready to deploy?** See README.md for Google Cloud Run and Vertex AI deployment instructions.

---

**🎉 Enjoy exploring the Fraud Detection Platform!**
