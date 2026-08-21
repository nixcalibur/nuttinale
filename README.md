# Problem Statement

League of Legends Pro Play generates an enormous amount of information across matches, drafts, teams, champions, patches, and regions. Most tools either focus on solo queue or expose raw statistics without explaining what actually matters.

# Solution

A Pro Play intelligence platform for League of Legends that helps casual viewers understand the competitive meta without spending hours studying VODs and spreadsheets. Using professional match data exclusively, the platform surfaces champion and team trends, analyzes drafts, explains emerging meta strategies, and provides context-aware pick/ban recommendations. Instead of simply showing statistics, it turns Pro Play data into concise, actionable insights.

# Target User

Me, as a casual viewer. It's too hard to follow what's going on and it's hard to keep up with the meta. I want to be able to look at a champion and see how they're doing in pro play and what they're good at. I want to be able to look at a team and see how they're doing and what they're good at. I want to be able to look at a match and see what happened and why it happened. 

# Special Feature

1. It will not just tell the stats, it will tell the story behind them. For example:

 -> K'Sante: 68% presence

Instead:

 -> Why is K'Sante being picked?

And answer from the data:

- blind-pick strength
- matchup coverage
- team synergy
- player comfort
- side priority
- draft flexibility
- patch changes

The product should continually turn:

Data -> Pattern -> Explanation -> Decision

2. Pick/Ban Advice needs context

I'd avoid making it a generic:

“Best champions: X, Y, Z.”

Instead:

“What should I pick here?”

Give the system context:

Patch
Side
Previous picks
Previous bans
Opponent team
Your team
Region/league
Recent meta

Then produce:

Suggested picks

1. Champion X — 91/100

Why:

Strong into opponent's current draft
High priority on this patch
Good synergy with your existing picks
Frequently used by this team

2. Champion Y — 86/100

Why...

This turns your statistics into an actual decision-support tool.

3. . Make Draft Analysis much deeper

This is potentially your most valuable feature.

Don't just show:

Champion A was picked → Champion B was picked → Champion C was banned.

Instead, analyze the draft as a sequence of decisions.

For example:

Draft Analysis

Blue side

Ban A — removes opponent's highest-priority comfort pick
Pick B — establishes jungle priority
Pick C — creates B/C synergy
Ban D — removes counter to B
Pick E — completes engage + scaling composition
Draft verdict

Blue side: 8.2/10

What worked

Strong first-pick value
Two reliable engage options
Good scaling

Risk

Weak early bot lane
Limited tools against split push

Key decision

The second ban phase effectively forced Red side to reveal its top-lane matchup before Blue's final pick.

That's much more interesting than statistics alone.

# Separate “Meta” from “Stats”

This is important.

A champion having a 65% win rate doesn't necessarily mean it's the strongest champion.

You want to distinguish:

Performance

Win rate
KDA
GD@15
DPM
etc.

Priority

Pick rate
Ban rate
Presence
First-pick rate

Context

Side
Patch
Region
Series/game
Team
Role
Draft position

Trend

Rising/falling priority
Recent performance
New builds/compositions
Patch changes

Then your product can say:

Champion X is not the highest-win-rate champion, but it is currently the highest-priority blind pick.

That's a much more sophisticated insight.