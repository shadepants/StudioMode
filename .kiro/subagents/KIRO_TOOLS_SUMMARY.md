# Kiro-Specific Tools for Subagents Project

**Created:** January 30, 2026  
**Purpose:** Summary of all Kiro IDE-specific tools, hooks, agents, and steering documents for the parallel subagents refactoring project

---

## Overview

This document catalogs all Kiro-specific tools created to accelerate development on the subagents project. These tools provide automation, guidance, and context specifically for Team Kiro working in Kiro IDE.

---

## 1. Kiro Hooks (`.kiro/hooks/`)

Hooks provide event-driven automation in Kiro IDE. They trigger agent actions based on file events.

### 1.1 Test on Save Hook
**File:** `.kiro/hooks/subagents-test-on-save.kiro.hook`

**Trigger:** When any Python file in `.kiro/subagents/` is saved  
**Action:** Automatically run relevant tests using pytest

**Use Case:** Immediate feedback on code changes. If you save a test file, it runs that test. If you save a source file, it runs the corresponding test file.

**Example:**
```
Save: .kiro/subagents/plugins/kiro/kiro_context_provider.py
→ Runs: pytest plugins/kiro/tests/test_kiro_context_provider.py -v
```

### 1.2 Format on Save Hook
**File:** `.kiro/hooks/subagents-format-on-save.kiro.hook`

**Trigger:** When any Python file in `.kiro/subagents/` is saved  
**Action:** Automatically format code with black and isort

**Use Case:** Maintain consistent code style without manual formatting commands.

**Example:**
```
Save: .kiro/subagents/plugins/kiro/kiro_filesystem_adapter.py
→ Runs: black <file> && isort <file>
```

### 1.3 Phase Update Reminder Hook
**File:** `.kiro/hooks/subagents-phase-update.kiro.hook`

**Trigger:** When phase documents are modified (`*COMPLETE.md`, `*KICKOFF.md`, `*SPEC.md`)  
**Action:** Remind to update `PROJECT_STATUS.md` and `NEXT_STEPS.md`

**Use Case:** Keep project status documents in sync with phase progress.

**Example:**
```
Save: .kiro/subagents/PHASE_2B_COMPLETE.md
→ Reminds: "Update PROJECT_STATUS.md and NEXT_STEPS.md"
```

---

## 2. Steering Documents (`.kiro/steering/`)

Steering documents provide context-aware guidance that's automatically included when working on specific files.

### 2.1 Subagents Development Guide
**File:** `.kiro/steering/subagents-development.md`

**Applies to:** All files in `.kiro/subagents/**`  
**Inclusion:** Automatic (fileMatch pattern)

**Contents:**
- Quick project context
- Team boundaries (what Team Kiro can/cannot modify)
- Development workflow
- Testing commands
- Code standards
- Common tasks
- Troubleshooting
- Performance patterns

**Use Case:** Provides comprehensive guidance whenever you're working on subagents files. Ensures you follow team boundaries and best practices.

---

## 3. Agent Definitions (`.kiro/agents/`)

Agent definitions provide role-specific context and constraints for focused work sessions.

### 3.1 Subagents Kiro Developer Agent
**File:** `.kiro/agents/subagents-kiro.md`

**Role:** Subagents Kiro Developer (Team Kiro)  
**Workspace:** `.kiro/subagents/plugins/kiro/`

**Contents:**
- Role definition and project context
- Team boundaries (CRITICAL - what you can/cannot modify)
- Key documents to read
- Specialized tools (Kiro tools, testing commands)
- Core interfaces (ContextProvider, FileSystemAdapter, TemplateEngine)
- Development workflow
- Code standards (type hints, docstrings, Kiro tools usage)
- Performance patterns (retry logic, monitoring)
- Collaboration tone and communication protocol
- Success metrics and current status

**Use Case:** Activate this agent when working on Kiro plugin development. Provides focused context and constraints for Team Kiro work.

**Activation:**
```
/agents subagents-kiro
```

---

## 4. Complementary Tools for Team Studio

### 4.1 Subagents Studio Developer Agent
**File:** `.gemini/agents/subagents-studio.md`

**Role:** Subagents Studio Developer (Team Studio)  
**Workspace:** `.kiro/subagents/core/`, `.kiro/subagents/agents/`, `.kiro/subagents/plugins/studio/`

**Contents:**
- Role definition and project context
- Team boundaries (what Team Studio can/cannot modify)
- Current phase tasks (Phase 2A - Agent Refactoring)
- Core interfaces (read-only, do not modify)
- Specialized tools (Linggen, testing commands)
- Refactoring patterns for Phase 2A
- Collaboration tone and communication protocol
- Architectural anchors and memory references

**Use Case:** Provides focused context for Team Studio (Gemini + Antigravity IDE) working on core system and agent refactoring.

**Note:** This is for Team Studio's use in Gemini/Antigravity IDE, not for Kiro IDE.

---

## 5. Development Documents (`.kiro/subagents/`)

These documents were created earlier to support both teams:

### 5.1 Testing Guide
**File:** `.kiro/subagents/TESTING_GUIDE.md` (~1,200 lines)

Comprehensive testing guide with templates, fixtures, and best practices.

### 5.2 Development Workflow
**File:** `.kiro/subagents/DEVELOPMENT_WORKFLOW.md` (~1,000 lines)

Development workflow, code standards, Git workflow, and collaboration patterns.

### 5.3 CI/CD Setup
**File:** `.kiro/subagents/CI_CD_SETUP.md` (~800 lines)

GitHub Actions workflows, pre-commit hooks, Docker setup, and deployment automation.

### 5.4 Quick Reference
**File:** `.kiro/subagents/QUICK_REFERENCE.md` (~400 lines)

One-page reference card with commands, interfaces, and quick lookups.

### 5.5 Plugin Development Template
**File:** `.kiro/subagents/PLUGIN_DEVELOPMENT_TEMPLATE.md` (~1,400 lines)

Complete template for creating new IDE plugins (e.g., VSCode, IntelliJ).

---

## 6. Usage Patterns

### 6.1 Starting Work on Kiro Plugin

```bash
# 1. Activate the agent (optional but recommended)
/agents subagents-kiro

# 2. Navigate to subagents directory
cd .kiro/subagents

# 3. Check current status
cat PROJECT_STATUS.md

# 4. Check what to do next
cat NEXT_STEPS.md

# 5. Run tests to ensure everything passes
pytest plugins/kiro/tests/ -v

# 6. Make your changes to plugins/kiro/

# 7. Save files (hooks will auto-format and auto-test)

# 8. Check coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro --cov-report=term-missing
```

### 6.2 Working with Hooks

Hooks run automatically when you save files. You don't need to do anything special.

**To disable a hook temporarily:**
1. Open the hook file in `.kiro/hooks/`
2. Change `"type": "fileEdited"` to `"type": "userTriggered"`
3. Save the file
4. The hook will now only run when you manually trigger it

**To re-enable:**
1. Change back to `"type": "fileEdited"`
2. Save the file

### 6.3 Using Steering Documents

Steering documents are automatically included when you work on matching files. You don't need to do anything - Kiro will include the relevant guidance automatically.

**To check what steering applies:**
1. Open a file in `.kiro/subagents/`
2. The `subagents-development.md` steering will be automatically included
3. You'll see the guidance in your context

### 6.4 Using Agent Definitions

**To activate an agent:**
```
/agents subagents-kiro
```

**To deactivate:**
```
/agents off
```

**To check current agent:**
```
/agents status
```

---

## 7. Tool Relationships

```
┌─────────────────────────────────────────────────────────────┐
│                    Kiro IDE Environment                      │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Hooks      │  │  Steering    │  │   Agents     │      │
│  │  (Events)    │  │  (Context)   │  │   (Roles)    │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │               │
│         │                  │                  │               │
│         ▼                  ▼                  ▼               │
│  ┌─────────────────────────────────────────────────┐        │
│  │         Subagents Project Workspace             │        │
│  │      .kiro/subagents/plugins/kiro/              │        │
│  └─────────────────────────────────────────────────┘        │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

**Hooks:** Provide automation (auto-test, auto-format, reminders)  
**Steering:** Provide context-aware guidance (team boundaries, standards)  
**Agents:** Provide role-specific focus (constraints, workflows, tools)

All three work together to create a productive development environment for Team Kiro.

---

## 8. Benefits

### 8.1 Automation
- **Auto-testing:** Immediate feedback on code changes
- **Auto-formatting:** Consistent code style without manual commands
- **Auto-reminders:** Keep project status documents in sync

### 8.2 Guidance
- **Context-aware:** Steering documents automatically included when needed
- **Role-specific:** Agent definitions provide focused context
- **Team boundaries:** Clear constraints on what you can/cannot modify

### 8.3 Productivity
- **Quick reference:** One-page cheat sheet for common commands
- **Testing guide:** Comprehensive testing patterns and templates
- **Development workflow:** Clear process for making changes

### 8.4 Quality
- **Code standards:** Enforced through hooks and steering
- **Interface compliance:** Clear interface definitions and validation
- **Test coverage:** Automated testing on every save

---

## 9. Maintenance

### 9.1 Updating Hooks
When you need to modify hook behavior:
1. Edit the hook file in `.kiro/hooks/`
2. Save the file
3. Kiro will automatically reload the hook

### 9.2 Updating Steering
When you need to update guidance:
1. Edit `.kiro/steering/subagents-development.md`
2. Save the file
3. The updated guidance will be included automatically

### 9.3 Updating Agents
When you need to update agent context:
1. Edit `.kiro/agents/subagents-kiro.md`
2. Save the file
3. Reactivate the agent: `/agents subagents-kiro`

---

## 10. Future Enhancements

### 10.1 Potential Hooks
- **Pre-commit hook:** Run full test suite before committing
- **Coverage threshold hook:** Warn if coverage drops below threshold
- **Documentation sync hook:** Update docs when interfaces change

### 10.2 Potential Steering
- **Phase-specific steering:** Different guidance for each phase
- **Integration testing steering:** Specific guidance for integration tests
- **Performance optimization steering:** Guidance for performance work

### 10.3 Potential Agents
- **Integration tester agent:** Focused on integration testing
- **Performance optimizer agent:** Focused on performance work
- **Documentation writer agent:** Focused on documentation updates

---

## 11. Troubleshooting

### 11.1 Hook Not Triggering
**Problem:** Hook doesn't run when you save a file

**Solutions:**
1. Check the hook file syntax (must be valid JSON)
2. Check the file pattern matches your file
3. Check Kiro hook logs for errors
4. Try restarting Kiro IDE

### 11.2 Steering Not Included
**Problem:** Steering document not automatically included

**Solutions:**
1. Check the `fileMatchPattern` in the steering frontmatter
2. Verify you're working on a matching file
3. Check Kiro steering logs for errors
4. Try manually including: `#.kiro/steering/subagents-development.md`

### 11.3 Agent Not Activating
**Problem:** Agent doesn't activate with `/agents` command

**Solutions:**
1. Check the agent file exists in `.kiro/agents/`
2. Check the agent file syntax (must be valid markdown)
3. Try: `/agents list` to see available agents
4. Try full path: `/agents .kiro/agents/subagents-kiro.md`

---

## 12. Summary

**Total Tools Created:**
- 3 Kiro hooks (automation)
- 1 Kiro steering document (guidance)
- 1 Kiro agent definition (role-specific context)
- 1 Gemini agent definition (for Team Studio)
- 5 development documents (shared between teams)

**Total Lines of Code/Documentation:**
- Hooks: ~150 lines
- Steering: ~400 lines
- Agents: ~800 lines (Kiro + Gemini)
- Development docs: ~5,000 lines
- **Total: ~6,350 lines**

**Impact:**
- Faster development through automation
- Better code quality through standards enforcement
- Clearer team boundaries through guidance
- More focused work through role-specific agents

---

**Last Updated:** January 30, 2026  
**Maintained by:** Team Kiro  
**Related Documents:**
- `NEW_TOOLS_SUMMARY.md` - Overview of development documents
- `PROJECT_STATUS.md` - Current project status
- `NEXT_STEPS.md` - What to do next
