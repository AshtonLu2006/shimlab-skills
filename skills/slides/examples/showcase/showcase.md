---
type: presentation
title: Showcase - Can we build it?
date: 2026-11-29
deck-title: Can we build it? A slides showcase
deck-date: 2026-11-29
deck-affiliation: mig
---
%% One slide per template (13), plus a TikZ figure. All content is invented. Syntax: ../../templates.md. %%

## Cover
%% template: cover %%

title: Can we build it? Site report for the new town hall

# Week 7 progress

## Bob's crew lays more bricks each day

- Daily output rose from 420 to 700 bricks across the week[^log]
  - The Thursday jump follows the new mortar mixer
- Wendy's crew started slower but ==matched Bob's crew on Wednesday==
- Rain stopped no work this week
  - **Scoop** moved the spoil heap before the storm on Tuesday

## Bricks laid per day, by crew

![[bricks-per-day.png]]
Figure: Bricks laid per day in week 7, split by crew.

> [!note]
> Speaker note: say that Friday's count includes the garden wall.

## The town hall replaces the empty lot

![[site-plan-before.png|a) Before]]
![[site-plan-after.png|b) After]]
Figure: Site plan before work began and with the finished town hall.

## Longer booms carry less

- Safe load falls as the boom gets longer
- Two of the three test lifts stayed under the safe-load curve
- The 35 m lift went **over the limit**
- It is reported as a near miss

![[crane-load.png]]
Figure: Safe crane load against boom length, with this week's test lifts.

## Two crews split the work

### Bob's crew

- Walls and roof
- Foundations finished in week 3
- Uses the new mortar mixer

### Wendy's crew

- Wiring and plumbing
- First fix done in week 6
- Shares Scoop with Bob's crew

## Materials used to date

| Material | Ordered | Used | Left |
|---|---:|---:|---:|
| Bricks | 20 000 | 14 460 | 5 540 |
| Cement (bags) | 400 | 310 | 90 |
| Timber (m) | 1 200 | 640 | 560 |
| Roof tiles | 3 000 | 0 | 3 000 |

## A wall needs bricks in proportion to its area

$$
N = \left\lceil \frac{A\,(1 + w)}{(\ell + j)(h + j)} \right\rceil
$$

---

$A$ is the wall area, $\ell \times h$ the brick face, $j$ the joint width and $w$ the waste allowance.

## The brick count in five lines of Python

```python
import math

def bricks_needed(area_m2, length=0.215, height=0.065, joint=0.01, waste=0.05):
    """Bricks for a wall of area_m2, with joints and a waste allowance."""
    per_brick = (length + joint) * (height + joint)
    return math.ceil(area_m2 * (1 + waste) / per_brick)
```

`bricks_needed(12.5)` returns 778 for one side of the garden wall.

## Site progress runs a few points behind the plan

![[site-progress.png]]
Figure: Percent complete each week against the planned rate.

## The crane lifts in three stages

```tikz
\begin{tikzpicture}[node distance=16mm, box/.style={draw, rounded corners=2pt, minimum width=26mm, minimum height=10mm, align=center}]
\node[box] (a) {Hook\\the load};
\node[box, right=of a] (b) {Lift\\clear};
\node[box, right=of b, draw=accent1, text=accent1] (c) {Swing and\\lower};
\draw[-Latex] (a) -- (b);
\draw[-Latex] (b) -- (c);
\end{tikzpicture}
```
Figure: The three stages of every crane lift on site.

## References

Builder, B. (2026). Can we fix it? Notes on site safety. *Journal of Small Construction*, 12, 1-9.

Wendy, W. (2025). Yes we can: wiring a town hall on time. *Electrical Works Review*, 4, 33-41.

## Acknowledgements

![[avatar-wendy.png|Wendy]]
![[avatar-scoop.png|Scoop]]
![[avatar-muck.png|Muck]]
![[logo-builders-co.png]]

## Questions?
%% template: end %%

[^log]: Site log, week 7
