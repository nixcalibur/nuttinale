# League of Legends Pro Play Intelligence

> **Turn professional League of Legends data into insights you can actually understand.**

## Overview

League of Legends Pro Play generates an enormous amount of information across matches, drafts, teams, champions, patches, roles, and regions.

Most existing tools fall into one of two categories:

* **Solo queue analytics** that don't reflect the realities of professional play.
* **Raw statistical dashboards** that show *what* happened without explaining *why* it matters.

This project aims to bridge that gap.

It is a **Pro Play intelligence platform for League of Legends** designed to help casual viewers understand the competitive meta without spending hours studying VODs, spreadsheets, and statistics.

Rather than simply presenting numbers, the platform transforms professional match data into:

**Data → Pattern → Explanation → Decision**

---

# Problem

Following the professional League of Legends meta is difficult.

A viewer might know that a champion has a high presence rate, or that a team has recently been winning, but those numbers don't necessarily explain:

* Why is this champion being prioritized?
* What makes this team successful?
* Why did a draft succeed or fail?
* What changed after the latest patch?
* Why is a champion suddenly being picked more often?
* What should a team pick given the current draft?

The goal is to provide the **context behind the statistics**, rather than forcing users to discover it themselves.

---

# Product Vision

The platform should answer three fundamental questions:

### 1. What's happening?

Identify important trends across professional League of Legends.

### 2. Why is it happening?

Explain the underlying factors driving those trends.

### 3. What does it mean?

Turn those insights into useful decisions and context.

The product should continually transform:

> **Data → Pattern → Explanation → Decision**

---

# Target User

The primary user is a **casual Pro Play viewer**.

Someone who enjoys watching professional League of Legends but doesn't have the time or expertise to constantly track:

* Every patch
* Every league
* Every team
* Every player
* Every champion matchup
* Every draft trend
* Every emerging strategy

The platform should make that information accessible without requiring the user to become a data analyst.

### As a viewer, I want to:

* Look up a champion and understand how they're performing in Pro Play.
* Understand what a champion is good at and why teams prioritize it.
* Look up a team and understand its strengths, weaknesses, and tendencies.
* Analyze a match and understand what happened and why.
* Understand the current competitive meta at a glance.
* Get context around drafts rather than simply seeing pick/ban statistics.

---

# Core Principles

## Explain, Don't Just Display

The platform should avoid treating statistics as the final answer.

For example, instead of:

> **K'Sante — 68% Presence**

the platform should answer:

> **Why is K'Sante being picked?**

And derive the explanation from the underlying data.

Potential contributing factors could include:

* Blind-pick strength
* Matchup coverage
* Team synergy
* Player comfort
* Side priority
* Draft flexibility
* Patch changes
* Regional differences
* Recent performance

The goal is not to manufacture a narrative, but to **identify meaningful patterns in the data and explain them clearly**.

---

# Context-Aware Pick & Ban Advice

Pick/ban recommendations should not be generic tier lists.

Avoid:

> **Best Champions: X, Y, Z**

Instead, answer:

> **What should I pick here?**

Recommendations should consider the current draft and competitive context.

### Draft Context

The recommendation engine should be able to consider:

* Patch
* Side
* Previous picks
* Previous bans
* Opponent team
* Your team
* Region / league
* Recent meta
* Champion priority
* Team tendencies
* Player tendencies
* Matchup data
* Composition synergy

### Example

**Champion X — 91/100**

**Why:**

* Strong into the opponent's current draft
* High priority on the current patch
* Strong synergy with your existing picks
* Frequently played by this team
* Provides useful draft flexibility

---

**Champion Y — 86/100**

**Why:**

* Strong matchup into the opponent's primary threat
* Fits the team's preferred composition
* Increasing in priority across recent games

The recommendation should explain **why** a champion is being suggested, not simply rank it.

This turns statistical analysis into an actual **decision-support tool**.

---

# Deep Draft Analysis

Draft analysis is potentially one of the platform's most valuable features.

A traditional draft view might show:

> Champion A → Champion B → Champion C → Champion D

That tells the viewer what happened, but not what the teams were trying to accomplish.

Instead, the platform should analyze the draft as a **sequence of decisions**.

### Example

## Draft Analysis

### Blue Side

**Ban A**
Removes the opponent's highest-priority comfort pick.

**Pick B**
Establishes jungle priority and opens multiple composition paths.

**Pick C**
Creates strong B/C synergy.

**Ban D**
Removes a major counter to B.

**Pick E**
Completes an engage + scaling composition.

### Draft Verdict

**Blue Side — 8.2/10**

**What worked**

* Strong first-pick value
* Multiple reliable engage options
* Strong scaling
* Flexible final-pick options

**Risk**

* Weak early bot lane
* Limited tools against split-push compositions

**Key Decision**

The second ban phase effectively forced Red Side to reveal its top-lane matchup before Blue Side's final pick.

This is significantly more useful than displaying pick/ban statistics alone.

The objective is to reconstruct the **strategic logic of the draft** from observable data.

---

# Meta ≠ Stats

A critical distinction of the platform is separating **performance** from **priority**.

A champion with a 65% win rate is not necessarily the strongest or most important champion in the current meta.

The platform should separate information into several dimensions.

## Performance

Measures how well a champion is performing.

Examples:

* Win rate
* KDA
* GD@15
* DPM
* CSD@15
* XPD@15
* Objective participation
* Damage share

## Priority

Measures how much professional teams value the champion.

Examples:

* Pick rate
* Ban rate
* Presence
* First-pick rate
* Blind-pick rate

## Context

Explains where and how the champion is being used.

Examples:

* Side
* Patch
* Region
* League
* Series / game
* Team
* Player
* Role
* Draft position
* Matchup
* Composition

## Trend

Shows how the champion's role in the meta is changing.

Examples:

* Rising / falling priority
* Recent performance
* Recent pick/ban changes
* Emerging builds
* New compositions
* New counters
* Patch changes

This allows the platform to produce insights such as:

> **Champion X isn't the highest-win-rate champion, but it is currently the highest-priority blind pick in Pro Play.**

That distinction is far more meaningful than a simple leaderboard.

---

# The Pro Play Brief

The platform's primary landing experience should not be a giant statistics dashboard.

The goal is to solve the user's biggest problem:

> **"I don't have time to keep up with everything happening in Pro Play."**

The answer is the **Pro Play Brief**.

A concise summary of the most important developments happening across competitive League of Legends.

## Today's Pro Play Brief

### 5 Things You Should Know

🔥 **Priority Pick**
Champion X — 82% presence across major regions.

📈 **Rising**
Champion Y has increased from 18% → 47% presence over the last two weeks.

🚫 **Must-Ban**
Champion Z has a 73% win rate when Blue Side teams leave it open.

🧩 **Draft Trend**
Teams are increasingly trading first-pick ADC priority for early jungle priority.

👀 **Team Trend**
Gen.G are prioritizing early-game objective setups more frequently than the league average.

Each insight should provide an immediate explanation and a path to deeper analysis.

> **Want to understand why?**

Clicking an insight should take the user from the high-level conclusion to the underlying:

**Matches → Drafts → Statistics → Evidence**

This creates a layered experience where users can consume as much or as little information as they want.

---

# Product Structure

The platform should be organized around several interconnected areas.

### Champion Intelligence

Understand:

* Current priority
* Performance
* Matchups
* Draft positions
* Team/player usage
* Patch history
* Trends
* Strengths and weaknesses

### Team Intelligence

Understand:

* Team identity
* Champion priorities
* Draft tendencies
* Composition preferences
* Player comfort picks
* Early-game tendencies
* Objective preferences
* Strengths and weaknesses
* Differences from the league average

### Match Intelligence

Understand:

* What happened
* Why the draft happened
* Key draft decisions
* Composition strengths
* Win conditions
* Turning points
* Team tendencies
* Relevant statistical evidence

### Meta Intelligence

Understand:

* What's currently strong
* What's becoming popular
* What's falling out of priority
* Which strategies are emerging
* How the meta differs between regions
* How patches are changing professional play

### Draft Intelligence

Understand:

* Why picks and bans matter
* How each decision changes the available options
* Composition strengths and weaknesses
* Counter-picks
* Synergies
* Draft flexibility
* Final composition evaluation

---

# Design Philosophy

The product should prioritize **clarity over information density**.

A user shouldn't need to understand every statistic to understand the conclusion.

Instead of:

> Presence: 68%
> Win Rate: 54.2%
> First Pick: 41%
> Ban Rate: 52%
> GD@15: +142

the platform should be capable of saying:

> **K'Sante remains one of the most valuable blind picks in Pro Play.**
>
> His high priority is driven less by raw win rate and more by his ability to survive early draft phases, fit multiple compositions, and provide reliable frontline value.

The statistics should still be available — but they should **support the explanation rather than replace it**.

---

# Guiding Question

Every feature should ultimately answer:

> **"So what?"**

A statistic without context is data.

A pattern with context becomes an insight.

An insight that informs a decision becomes intelligence.

That is the core purpose of this platform.

---

# Product Loop

The complete experience should follow a simple progression:

```text
Professional Match Data
        ↓
     Statistics
        ↓
      Patterns
        ↓
     Context
        ↓
   Explanation
        ↓
     Insight
        ↓
     Decision
```

The end goal is not to build another League of Legends statistics website.

It is to build a **Pro Play intelligence layer** that makes competitive League easier to understand.
