# Kiro Quick Start Guide - Subagents Project

**Purpose:** Get started quickly with Kiro-specific tools for the subagents project  
**Audience:** Team Kiro developers using Kiro IDE  
**Time to Complete:** 5 minutes

---

## 🚀 Quick Start (30 seconds)

```bash
# 1. Activate the Kiro agent
/agents subagents-kiro

# 2. Navigate to workspace
cd .kiro/subagents

# 3. Check status
cat PROJECT_STATUS.md

# 4. Run tests
pytest plugins/kiro/tests/ -v
```

**Done!** You're ready to work. The hooks will auto-format and auto-test as you save files.

---

## 📋 What You Get

### Automatic Features (No Setup Required)

✅ **Auto-testing** - Tests run when you save Python files  
✅ **Auto-formatting** - Code formatted with black/isort on save  
✅ **Auto-reminders** - Reminded to update status docs  
✅ **Context guidance** - Steering included automatically  
✅ **Team boundaries** - Clear constraints on what you can modify

### Manual Features (Activate When Needed)

🎯 **Agent mode** - Focused context for Kiro plugin work  
📚 **Quick reference** - One-page command cheat sheet  
🧪 **Testing guide** - Comprehensive testing patterns  
📖 **Development workflow** - Clear process for changes

---

## 🎯 Activate Agent Mode (Recommended)

```bash
# Activate the Subagents Kiro Developer agent
/agents subagents-kiro
```

**What this does:**
- Loads role-specific context
- Sets team boundaries (what you can/cannot modify)
- Provides focused guidance for Kiro plugin work
- Includes all relevant tools and commands

**When to use:**
- Starting a new work session
- Switching to subagents work from other tasks
- Need focused context and constraints

**To deactivate:**
```bash
/agents off
```

---

## 📁 Your Workspace

**You Own (Full Ownership):**
```
.kiro/subagents/plugins/kiro/     ✅ Modify freely
.kiro/hooks/                       ✅ Create Kiro hooks
.kiro/steering/                    ✅ Create Kiro steering
.kiro/agents/                      ✅ Create Kiro agents
```

**Read-Only (Team Studio Owns):**
```
.kiro/subagents/core/              ❌ Do not modify
.kiro/subagents/agents/            ❌ Do not modify
.kiro/subagents/factory/           ❌ Do not modify
.kiro/subagents/plugins/studio/    ❌ Do not modify
```

**Why?** You're Team Kiro in a parallel development model. Team Studio (Gemini + Antigravity) owns the core system.

---

## 🔧 Essential Commands

### Testing
```bash
# Run all Kiro plugin tests
pytest plugins/kiro/tests/ -v

# Run specific test file
pytest plugins/kiro/tests/test_kiro_context_provider.py -v

# Run with coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro --cov-report=term-missing

# Run integration tests (requires real Kiro tools)
pytest plugins/kiro/tests/test_integration_real_tools.py -v -m integration
```

### Code Quality
```bash
# Format code (or just save - hook does this automatically)
black plugins/kiro/
isort plugins/kiro/

# Type checking (if mypy available)
mypy plugins/kiro/
```

### Status Checks
```bash
# Check project status
cat PROJECT_STATUS.md

# Check what to do next
cat NEXT_STEPS.md

# Check quick reference
cat QUICK_REFERENCE.md
```

---

## 🪝 Hooks (Automatic)

Hooks run automatically when you save files. No setup required.

### Test on Save
**Trigger:** Save any `.py` file in `.kiro/subagents/`  
**Action:** Runs relevant tests

**Example:**
```
Save: plugins/kiro/kiro_context_provider.py
→ Runs: pytest plugins/kiro/tests/test_kiro_context_provider.py -v
```

### Format on Save
**Trigger:** Save any `.py` file in `.kiro/subagents/`  
**Action:** Formats with black and isort

**Example:**
```
Save: plugins/kiro/kiro_filesystem_adapter.py
→ Runs: black <file> && isort <file>
```

### Phase Update Reminder
**Trigger:** Save phase documents (`*COMPLETE.md`, `*KICKOFF.md`, `*SPEC.md`)  
**Action:** Reminds to update status docs

**Example:**
```
Save: PHASE_2B_COMPLETE.md
→ Reminds: "Update PROJECT_STATUS.md and NEXT_STEPS.md"
```

---

## 📖 Steering (Automatic)

Steering documents are automatically included when you work on matching files.

### Subagents Development Guide
**Applies to:** All files in `.kiro/subagents/**`  
**Provides:**
- Team boundaries
- Development workflow
- Testing commands
- Code standards
- Common tasks
- Troubleshooting

**You don't need to do anything** - Kiro includes this automatically when you work on subagents files.

---

## 🎓 Learning Resources

### Quick Reference (1 page)
```bash
cat QUICK_REFERENCE.md
```
Commands, interfaces, and quick lookups.

### Testing Guide (~1,200 lines)
```bash
cat TESTING_GUIDE.md
```
Comprehensive testing patterns and templates.

### Development Workflow (~1,000 lines)
```bash
cat DEVELOPMENT_WORKFLOW.md
```
Development standards and Git workflow.

### Kiro Tools Summary
```bash
cat KIRO_TOOLS_SUMMARY.md
```
Complete overview of all Kiro-specific tools.

---

## 🔄 Typical Workflow

### 1. Start Work Session
```bash
# Activate agent (optional but recommended)
/agents subagents-kiro

# Navigate to workspace
cd .kiro/subagents

# Check status
cat PROJECT_STATUS.md
cat NEXT_STEPS.md
```

### 2. Make Changes
```bash
# Run tests before changes
pytest plugins/kiro/tests/ -v

# Make your changes to plugins/kiro/
# (hooks will auto-format and auto-test as you save)

# Check coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro --cov-report=term-missing
```

### 3. Commit Changes
```bash
# Format code (if not already done by hook)
black plugins/kiro/
isort plugins/kiro/

# Run full test suite
pytest plugins/kiro/tests/ -v

# Commit with conventional commit message
git add plugins/kiro/
git commit -m "feat(kiro-plugin): add new feature"
```

### 4. Update Documentation
```bash
# Update USAGE.md if user-facing changes
# Update INTEGRATION_ISSUES.md if integration issues found
# Update PROJECT_STATUS.md if milestone reached
# Update docstrings (always)
```

---

## 🚨 Common Issues

### Hook Not Running
**Problem:** Hook doesn't trigger when you save

**Solution:**
1. Check hook file syntax (must be valid JSON)
2. Check file pattern matches your file
3. Restart Kiro IDE

### Tests Failing
**Problem:** Tests fail after changes

**Solution:**
```bash
# Run with verbose output
pytest plugins/kiro/tests/ -vv -s

# Run specific test
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_load_context -vv -s

# Check for import errors
python -c "from plugins.kiro import KiroContextProvider"
```

### Import Errors
**Problem:** Can't import from plugins.kiro

**Solution:**
```bash
# Ensure you're in the right directory
cd .kiro/subagents

# Check PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

---

## 📊 Current Status

**Phase:** Phase 2 (60% complete)  
**Your Status:** Phase 2B complete, waiting for Phase 3  
**Your Deliverables:** 4,020+ lines of code, 67 tests, production ready

**Next Actions:**
1. Wait for Phase 2 sync meeting
2. Review Phase 3 specification
3. Support Team Studio during Phase 3
4. Complete final documentation

---

## 🎯 Success Checklist

Before committing changes, verify:

- [ ] All tests pass: `pytest plugins/kiro/tests/ -v`
- [ ] Code formatted: `black plugins/kiro/ && isort plugins/kiro/`
- [ ] Coverage maintained: `pytest --cov=plugins/kiro`
- [ ] Type hints added: All functions have type hints
- [ ] Docstrings added: All functions have docstrings
- [ ] Documentation updated: USAGE.md, INTEGRATION_ISSUES.md, etc.
- [ ] Conventional commit: `feat/fix/docs/test(scope): message`

---

## 🔗 Related Documents

**Essential:**
- `PROJECT_STATUS.md` - Current project status
- `NEXT_STEPS.md` - What to do next
- `QUICK_REFERENCE.md` - One-page command reference

**Detailed:**
- `TESTING_GUIDE.md` - Comprehensive testing guide
- `DEVELOPMENT_WORKFLOW.md` - Development standards
- `KIRO_TOOLS_SUMMARY.md` - All Kiro-specific tools

**Plugin-Specific:**
- `plugins/kiro/USAGE.md` - Kiro plugin usage guide
- `plugins/kiro/INTEGRATION_ISSUES.md` - Known integration issues
- `plugins/kiro/PHASE_2B_COMPLETE.md` - Phase 2B completion report

---

## 💡 Pro Tips

1. **Use agent mode** - Activate `/agents subagents-kiro` for focused work
2. **Trust the hooks** - They'll auto-format and auto-test as you save
3. **Check status often** - `cat PROJECT_STATUS.md` keeps you aligned
4. **Read the steering** - It's automatically included and has valuable guidance
5. **Follow team boundaries** - Only modify `plugins/kiro/` directory
6. **Use Kiro tools** - Never use direct file operations (open, write, etc.)
7. **Test everything** - Run tests before and after changes
8. **Update docs** - Keep documentation current with every change

---

## 🎉 You're Ready!

You now have everything you need to work productively on the Kiro plugin:

✅ Automatic testing and formatting  
✅ Context-aware guidance  
✅ Role-specific focus  
✅ Clear team boundaries  
✅ Comprehensive documentation  
✅ Quick reference commands

**Start coding!** The tools will guide you along the way.

---

**Last Updated:** January 30, 2026  
**Version:** 1.0  
**Maintained by:** Team Kiro

**Questions?** Check `KIRO_TOOLS_SUMMARY.md` for detailed information about all tools.
