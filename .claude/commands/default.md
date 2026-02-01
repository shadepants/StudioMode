# Structured Development: default

9단계 AI Agent 기반 코드 작성 프로세스 - Create a code review workflow

---

## Overview

This workflow orchestrates 5 agent(s) to accomplish the task.

## Shared Documents

### Project Analysis

# Project Analysis

프로젝트 구조 및 컨벤션 분석 결과

<!-- Content will be filled by agents using [[project-analysis]] -->

### Blueprint Report

# Blueprint Report

## Summary

**Review Status**: ✅ APPROVED / ⚠️ NEEDS_CHANGES / ❌ REJECTED

**Reviewer**: [Agent ID]
**Date**: 2026-01-30T13:31:01.349Z

## Overall Assessment
<!-- High-level summary of the review -->

| Category | Score | Notes |
|----------|-------|-------|
| Code Quality | ⭐⭐⭐⭐⭐ | ... |
| Security | ⭐⭐⭐⭐⭐ | ... |
| Performance | ⭐⭐⭐⭐⭐ | ... |
| Testing | ⭐⭐⭐⭐⭐ | ... |
| Documentation | ⭐⭐⭐⭐⭐ | ... |

## Findings

### 🔴 Critical Issues
<!-- Must fix before approval -->

1. **[File:Line]** - Issue description
   - **Problem**:
   - **Recommendation**:
   - **Code**:
   ```typescript
   // problematic code
   ```

### 🟡 Warnings
<!-- Should fix, but not blocking -->

1. **[File:Line]** - Issue description
   - **Problem**:
   - **Recommendation**:

### 🟢 Suggestions
<!-- Nice to have improvements -->

1. **[File:Line]** - Suggestion
   - **Improvement**:

## What's Good
<!-- Positive feedback -->

- ✅ Good practice 1
- ✅ Good practice 2

## Checklist

### Code Quality
- [ ] Follows coding standards
- [ ] No code duplication
- [ ] Proper error handling
- [ ] Clear naming conventions

### Security
- [ ] No hardcoded credentials
- [ ] Input validation in place
- [ ] No SQL/XSS vulnerabilities
- [ ] Proper authentication/authorization

### Performance
- [ ] No N+1 queries
- [ ] Proper caching
- [ ] Optimized algorithms
- [ ] No memory leaks

### Testing
- [ ] Unit tests present
- [ ] Tests are meaningful
- [ ] Edge cases covered
- [ ] Mocks used appropriately

## Decision

**Final Decision**: APPROVED / NEEDS_CHANGES

**Reason**:
<!-- Explain the decision -->

**Required Changes** (if NEEDS_CHANGES):
1. [ ] Change 1
2. [ ] Change 2

---
*Review completed: 2026-01-30T13:31:01.349Z*


<!-- Document binding: [[blueprint-report]] -->

### Guardrails

# Guardrails

가드레일 및 안전 가이드라인

<!-- Content will be filled by agents using [[guardrails]] -->

### Code Review Guidelines

# Code Review Guidelines

## Summary

**Review Status**: ✅ APPROVED / ⚠️ NEEDS_CHANGES / ❌ REJECTED

**Reviewer**: [Agent ID]
**Date**: 2026-01-30T13:31:01.349Z

## Overall Assessment
<!-- High-level summary of the review -->

| Category | Score | Notes |
|----------|-------|-------|
| Code Quality | ⭐⭐⭐⭐⭐ | ... |
| Security | ⭐⭐⭐⭐⭐ | ... |
| Performance | ⭐⭐⭐⭐⭐ | ... |
| Testing | ⭐⭐⭐⭐⭐ | ... |
| Documentation | ⭐⭐⭐⭐⭐ | ... |

## Findings

### 🔴 Critical Issues
<!-- Must fix before approval -->

1. **[File:Line]** - Issue description
   - **Problem**:
   - **Recommendation**:
   - **Code**:
   ```typescript
   // problematic code
   ```

### 🟡 Warnings
<!-- Should fix, but not blocking -->

1. **[File:Line]** - Issue description
   - **Problem**:
   - **Recommendation**:

### 🟢 Suggestions
<!-- Nice to have improvements -->

1. **[File:Line]** - Suggestion
   - **Improvement**:

## What's Good
<!-- Positive feedback -->

- ✅ Good practice 1
- ✅ Good practice 2

## Checklist

### Code Quality
- [ ] Follows coding standards
- [ ] No code duplication
- [ ] Proper error handling
- [ ] Clear naming conventions

### Security
- [ ] No hardcoded credentials
- [ ] Input validation in place
- [ ] No SQL/XSS vulnerabilities
- [ ] Proper authentication/authorization

### Performance
- [ ] No N+1 queries
- [ ] Proper caching
- [ ] Optimized algorithms
- [ ] No memory leaks

### Testing
- [ ] Unit tests present
- [ ] Tests are meaningful
- [ ] Edge cases covered
- [ ] Mocks used appropriately

## Decision

**Final Decision**: APPROVED / NEEDS_CHANGES

**Reason**:
<!-- Explain the decision -->

**Required Changes** (if NEEDS_CHANGES):
1. [ ] Change 1
2. [ ] Change 2

---
*Review completed: 2026-01-30T13:31:01.349Z*


<!-- Document binding: [[code-review-guidelines]] -->

### Style Guide

# Code Style Guide

코드 스타일 가이드 (텍스트

<!-- Content will be filled by agents using [[style-guide]] -->

## Execution Steps

### Step 1: Requirements Analyst

**Description:** Requirements Analyst: 요구사항 분석 → 스펙 문서(MD) 작성

Use the Task tool to invoke the `requirements-analyst` agent:

```
Task(subagent_type="requirements-analyst", prompt="[Your task description here]")
```

### Step 2: Architect

**Description:** Architect: 아키텍처 설계 → 설계 문서 및 다이어그램 코드 작성

Use the Task tool to invoke the `architect` agent:

```
Task(subagent_type="architect", prompt="[Your task description here]")
```

### Step 3: Implementer

**Description:** Implementer: 소스 코드 구현

Use the Task tool to invoke the `implementer` agent:

```
Task(subagent_type="implementer", prompt="[Your task description here]")
```

### Step 4: Test Writer

**Description:** Test Writer: 테스트 코드 작성

Use the Task tool to invoke the `test-writer` agent:

```
Task(subagent_type="test-writer", prompt="[Your task description here]")
```

### Step 5: Code Reviewer

**Description:** Code Reviewer: 코드 품질/보안 검토

Use the Task tool to invoke the `code-reviewer` agent:

```
Task(subagent_type="code-reviewer", prompt="[Your task description here]")
```

⚠️ **Feedback Loop Enabled**
- Check the agent's response for success/failure status
- Retry up to 2 times if needed

---

## Important Notes

1. Execute agents in the order specified above
2. Pass relevant context and previous results to each agent
3. Handle feedback loops by checking response status
4. Log all execution steps for debugging
5. Stop execution if any agent fails fatally

