---
title: Omnissiah
slug: omnissiah
summary: An event-driven orchestrator I am building that gives each project in an issue tracker its own durable AI subject-matter expert, written in Python on the Claude Agent SDK. In development.
role: Sole software engineer (design and implementation)
stack: Python, Claude Agent SDK, GitHub App, Standupless, Linear, Amazon Bedrock
period: December 2026 to present (in development)
---

## Problem

Omnissiah is an event-driven orchestrator that gives each project in an issue tracker its own durable AI subject-matter expert. Each expert is one long-lived Claude agent that owns a scope: a tracker project plus the repository paths that belong to it.

## Architecture

- **Wake on change.** An expert wakes when something in its scope changes: a ticket enters scope, someone comments or mentions it, a review lands on its pull request, or CI fails.
- **Work the ticket.** It works the ticket, opens and reviews pull requests through its own GitHub App identity, and asks the experts who own other parts of the codebase to sign off on cross-boundary changes.
- **State.** The tracker and a resumed agent session are its only durable state.
- **Adapters.** It is written in Python on the Claude Agent SDK, with adapters for Standupless, Linear and GitHub.
- **Plumbing.** Event dedup, per-agent locking, traffic shaping and timed re-wakes all sit behind small typed interfaces.

## Key decisions and trade-offs

**The tracker is the record.** Because the tracker and a resumed agent session are the only durable state, everything an expert decides is written where people can read and override it.

**One expert per scope.** Each expert owns a tracker project plus the repository paths that belong to it, and changes that cross a boundary go to the expert that owns the other side for sign-off.

**Two modes, one codebase.** The same code is built to run in two modes: locally on a developer's own Claude login, or in the cloud on AWS. The cloud mode is serverless, with Bedrock and no always-on servers.

## Status

In development as of December 2026. The core event model, the scope registry, the SME turn loop and the pollers are on staging. Dogfooding is next, then the AWS deployment.

## Links

- [Omnissiah on GitHub](https://github.com/WebbPulse/Omnissiah)
