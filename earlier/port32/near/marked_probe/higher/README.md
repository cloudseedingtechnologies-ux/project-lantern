# Two strict opposite-feasibility cases at the F330 precision limit

This pair is a separate post-score investigation. The two streams have distinct full packets on every evaluated method. The same nearest K=(1,0,0,0) is correct for both. The exact acceptance boundary lies between their respective answers.

| Input | Closed interval for 2^360 M | Oracle | Original nine methods at q=1 |
|---|---|---|---|
| input0.raw | [1754141583,1754141584] | YES | HOLD |
| input1.raw | [-2224328762,-2224328761] | IMPOSSIBLE | HOLD |

Here M is the squared accuracy slack in minimum BF16 quantum units defined in the parent README. All nine methods keep 30 YES and 1 IMPOSSIBLE across the remaining addresses of each input. The following four all use F=330 at q=1. Beam32 and Round32 each charged 249 credits, Shelf32 244 and Swift 7,452. Each withheld for numerical uncertainty. The replay compares all 576 method calls against the raw referee, including 1,152 exact- and short-budget controls. The file check.py uses only the Python standard library, ../identity.py and the generated raw inputs. The comparison code also needs the sibling frozen scalar study, parent candidate.json and original scalar intake.

    python3 -IBS check.py | cmp - direct.json
    python3 -IBS judge.py | cmp - results.json

The source digest for family.py is f9a3cac5b31834bb967b6593ca79b469198bf9f46eb5bffab06f590628366a01. The candidate.json dependency was already fixed before this search. The initial pair uses the first mass profile and two existing leading columns. A third column of small signed differences reduces the remaining squared slack. A fourth column, whose sum is the product P36 times a short signed sum of shifted difference products, changes the answer. All coefficients are distributed as actual legal ticks. The final integer interval comparison is direct on the resulting physical rows. Search logs use the earlier scalar recurrence only for exploratory ordering. They carry no proof weight.

## Why more trustworthy exponential values alone are insufficient for a box sign test

For a fractional length F, enclose each ideal exact coordinate by its adjacent dyadic floor cell, [c,c+1] divided by 2^F. In all tested cells for F≥6 the first coordinate lies in (1/2,1] and the other three lie in [0,1/2). Nearestness is fixed. M increases in the first coordinate and decreases in each other. Thus its minimum and maximum over the entire box come from just two known corners. A strictly negative minimum and strictly positive maximum imply points with both signs even inside the half-open floor cell, by continuity.

On these two cases both signs occur at F=330 even if the floors are computed using the true exponentials. This concerns real vectors in a cell. It does not imply that two legal streams realize both signs in the same cell or that different proof information cannot resolve them.

Running ../geometry.py checks every fractional length from 6 to 360 inclusive. It compares the ideal floor-cell test to applying the existing radius-two sufficient conditions to exact floors. The latter table is an arithmetic sensitivity study, with no memory, speed, implementation or width conclusion.

| Input | First decisive closed cell | First decisive radius-two test |
|---|---:|---:|
| mass_yes | 230 | 232 |
| mass_no | 231 | 232 |
| side_yes | 243 | 245 |
| side_no | 239 | 240 |
| input0 | 331 | 336 |
| input1 | 333 | 334 |

These figures apply only to the listed inputs. Both the lower and higher precision sign tests used inclusive accuracy for valid deliveries and strict exclusion otherwise.

The first two finite shift searches left residuals above the design target. The third search used sorted finite-difference corrections under the available integer row capacities. It found this matched pair. A larger retrospective exploration did not meet its more ambitious target of 2^-350 within its fixed loop limits. This is a failed search, without any lower-bound implication. Scripts and logs preserve the failed approaches and all development choices. Run the search scripts from the parent marked_probe directory, with ../lens_audit available. They are optional.
