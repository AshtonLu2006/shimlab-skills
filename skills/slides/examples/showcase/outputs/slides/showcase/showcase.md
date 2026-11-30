---
marp: true
theme: brain
paginate: true
math: mathjax
lang: en-AU
title: "Can we build it? A slides showcase"
---

<!-- _class: cover -->
<!-- _paginate: skip -->

# Can we build it? Site report for the new town hall

<hr>

Bob the Builder · 29 November 2026 · Melbourne Integrative Genomics, The University of Melbourne

---

<!-- _class: section -->
<!-- _paginate: skip -->

# Week 7 progress

---

## Bob's crew lays more bricks each day

- Daily output rose from 420 to 700 bricks across the week<sup>1</sup>
  - The Thursday jump follows the new mortar mixer
- Wendy's crew started slower but <mark>matched Bob's crew on Wednesday</mark>
- Rain stopped no work this week
  - **Scoop** moved the spoil heap before the storm on Tuesday

<p class="footnotes"><sup>1</sup> Site log, week 7</p>

---

<!-- _class: figure -->

## Bricks laid per day, by crew

<figure>
<img src="assets/showcase-fig-01.webp" alt="Bar chart of bricks laid Monday to Friday by two crews; both rise, and they are level on Wednesday">
<figcaption>

**Figure 1.** Bricks laid per day in week 7, split by crew.

</figcaption>
</figure>

<!--
Speaker note: say that Friday's count includes the garden wall.
-->

---

<!-- _class: figure-pair -->

## The town hall replaces the empty lot

<figure>
<div class="subs">
<div class="sub">
<p><strong>a) Before</strong></p>
<img src="assets/showcase-fig-02.webp" alt="Site plan with a park, a car park and an empty lot">
</div>
<div class="sub">
<p><strong>b) After</strong></p>
<img src="assets/showcase-fig-03.webp" alt="The same site plan with the empty lot replaced by the new town hall">
</div>
</div>
<figcaption>

**Figure 2.** Site plan before work began and with the finished town hall.

</figcaption>
</figure>

---

<!-- _class: figure-side -->

## Longer booms carry less

<div class="cols">
<div>

- Safe load falls as the boom gets longer
- Two of the three test lifts stayed under the safe-load curve
- The 35 m lift went **over the limit**
- It is reported as a near miss

</div>
<div>

<figure>
<img src="assets/showcase-fig-04.webp" alt="Safe load falling with boom length, with three test lifts marked">
<figcaption>

**Figure 3.** Safe crane load against boom length, with this week's test lifts.

</figcaption>
</figure>

</div>
</div>

---

<!-- _class: two-column -->

## Two crews split the work

<div class="cols">
<div>

### Bob's crew

- Walls and roof
- Foundations finished in week 3
- Uses the new mortar mixer

</div>
<div>

### Wendy's crew

- Wiring and plumbing
- First fix done in week 6
- Shares Scoop with Bob's crew

</div>
</div>

---

<!-- _class: table -->

## Materials used to date

| Material | Ordered | Used | Left |
|---|---:|---:|---:|
| Bricks | 20 000 | 14 460 | 5 540 |
| Cement (bags) | 400 | 310 | 90 |
| Timber (m) | 1 200 | 640 | 560 |
| Roof tiles | 3 000 | 0 | 3 000 |

---

<!-- _class: equation -->

## A wall needs bricks in proportion to its area

$$
N = \left\lceil \frac{A\,(1 + w)}{(\ell + j)(h + j)} \right\rceil
$$

<hr>

$A$ is the wall area, $\ell \times h$ the brick face, $j$ the joint width and $w$ the waste allowance.

---

<!-- _class: code -->

## The brick count in five lines of Python

```python
import math

def bricks_needed(area_m2, length=0.215, height=0.065, joint=0.01, waste=0.05):
    """Bricks for a wall of area_m2, with joints and a waste allowance."""
    per_brick = (length + joint) * (height + joint)
    return math.ceil(area_m2 * (1 + waste) / per_brick)
```

`bricks_needed(12.5)` returns 778 for one side of the garden wall.

---

<!-- _class: figure -->

## Site progress runs a few points behind the plan

<figure>
<img src="assets/showcase-fig-05.webp" alt="Weekly percent complete rising from 8 to 88, a few points under the planned line">
<figcaption>

**Figure 4.** Percent complete each week against the planned rate.

</figcaption>
</figure>

---

<!-- _class: figure -->

## The crane lifts in three stages

<figure>
<img src="assets/showcase-tikz-0661ee655a.svg" alt="The three stages of every crane lift on site.">
<figcaption>

**Figure 5.** The three stages of every crane lift on site.

</figcaption>
</figure>

---

<!-- _class: references -->

## References

Builder, B. (2026). Can we fix it? Notes on site safety. *Journal of Small Construction*, 12, 1-9.

Wendy, W. (2025). Yes we can: wiring a town hall on time. *Electrical Works Review*, 4, 33-41.

---

<!-- _class: acknowledgements -->

## Acknowledgements

<div class="people">
<div class="person">
<img src="assets/showcase-fig-06.webp" alt="Wendy">
<p>Wendy</p>
</div>
<div class="person">
<img src="assets/showcase-fig-07.webp" alt="Scoop">
<p>Scoop</p>
</div>
<div class="person">
<img src="assets/showcase-fig-08.webp" alt="Muck">
<p>Muck</p>
</div>
<div class="logo-stack">
<img src="assets/showcase-fig-09.webp" alt="Builders Co.">
</div>
</div>

---

<!-- _class: end -->
<!-- _paginate: skip -->

# Questions?

<hr>

<div class="end-body">
<div class="contact">
<p>Bob the Builder</p>
<p>bob@builders.example</p>
</div>
</div>

<div class="logos">
<img src="assets/showcase-fig-10.webp" alt="Melbourne Integrative Genomics">
<span class="rule"></span>
<img src="assets/showcase-fig-11.svg" alt="The University of Melbourne">
</div>

<!--
build-deck data (for the /slides skill; removed before rendering)
{
  "generated-by": "build-deck 1.0.0",
  "source": "showcase.md",
  "source-sha256": "8ad503604d5da354f3a0807e7e31925ffe2052e76de7e265032986cc5720e74e",
  "order": [
    "Cover",
    "Week 7 progress",
    "Bob's crew lays more bricks each day",
    "Bricks laid per day, by crew",
    "The town hall replaces the empty lot",
    "Longer booms carry less",
    "Two crews split the work",
    "Materials used to date",
    "A wall needs bricks in proportion to its area",
    "The brick count in five lines of Python",
    "Site progress runs a few points behind the plan",
    "The crane lifts in three stages",
    "References",
    "Acknowledgements",
    "Questions?"
  ],
  "slides": {
    "Cover": {
      "template": "cover",
      "modifiers": []
    },
    "Week 7 progress": {
      "template": "section",
      "modifiers": []
    },
    "Bob's crew lays more bricks each day": {
      "template": "bullets",
      "modifiers": []
    },
    "Bricks laid per day, by crew": {
      "template": "figure",
      "modifiers": [],
      "alt": {
        "bricks-per-day.png": "Bar chart of bricks laid Monday to Friday by two crews; both rise, and they are level on Wednesday"
      }
    },
    "The town hall replaces the empty lot": {
      "template": "figure-pair",
      "modifiers": [],
      "alt": {
        "site-plan-before.png": "Site plan with a park, a car park and an empty lot",
        "site-plan-after.png": "The same site plan with the empty lot replaced by the new town hall"
      }
    },
    "Longer booms carry less": {
      "template": "figure-side",
      "modifiers": [],
      "alt": {
        "crane-load.png": "Safe load falling with boom length, with three test lifts marked"
      }
    },
    "Two crews split the work": {
      "template": "two-column",
      "modifiers": []
    },
    "Materials used to date": {
      "template": "table",
      "modifiers": []
    },
    "A wall needs bricks in proportion to its area": {
      "template": "equation",
      "modifiers": []
    },
    "The brick count in five lines of Python": {
      "template": "code",
      "modifiers": []
    },
    "Site progress runs a few points behind the plan": {
      "template": "figure",
      "modifiers": [],
      "alt": {
        "site-progress.png": "Weekly percent complete rising from 8 to 88, a few points under the planned line"
      }
    },
    "The crane lifts in three stages": {
      "template": "figure",
      "modifiers": []
    },
    "References": {
      "template": "references",
      "modifiers": []
    },
    "Acknowledgements": {
      "template": "acknowledgements",
      "modifiers": [],
      "alt": {
        "avatar-wendy.png": "Wendy",
        "avatar-scoop.png": "Scoop",
        "avatar-muck.png": "Muck",
        "logo-builders-co.png": "Builders Co."
      }
    },
    "Questions?": {
      "template": "end",
      "modifiers": []
    }
  }
}
-->
