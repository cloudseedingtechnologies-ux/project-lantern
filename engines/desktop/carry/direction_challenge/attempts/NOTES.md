# Development record

Only the parent directory's generator belongs to the frozen panel. These exploratory files used the standard library on Linux CPython 3.12.14, CPU 4 at nice 19, and public synthetic data.

* `trial.py` used two adjustable pitches with a centered Euler product. The sparse coverage left a residual near 2⁻¹³⁹ for the 256-wide coefficient 9 target at a cap of 128, well above the desired 2⁻²²⁰. `trial2.py` added a third pitch. It reached that goal on the small examples but materialized 38,772 choices at width 256.
* `tune.py` switched to searching the last pitch by bisection, with a peak penalty. At width 512 and peak 128 the proportional trial stalled near 2⁻²⁴³ against a 2⁻²⁷⁰ goal. `profiles.py` narrowed the array to 400 ticks to provide more rows per tick. The 400-wide residual cleared 2⁻²⁷². The early Echo trial also stalled near 2⁻²¹⁶ before 2⁻²²⁷ at peak 90.
* [preliminary/](preliminary/) retains the first complete version and its public certificate. It passed all paired signs but had a worst public absolute offset above 10⁻²⁴. `refine.py`, `tighter.py` and `residual.py` check alternative products and peak limits. Some candidates exceeded capacity. For example the Slant lengths (14,9,6,5,3,2,1) reached 782 ticks against a five-row capacity of 640 away from the middle.
* The final panel reuses Arc's coefficient 9 for Echo, changes its plane spacings, bounds the Arc spacing range and uses higher-order perturbations. The squared tangency residual allows especially small perturbations even with less precise scalar calibration. All five families were retained, and no reader feedback entered the choices.

To revisit the exploratory scripts, run each with `taskset -c 4 nice -n 19 python3 -IBS` in this directory. The preliminary scripts run from their own subdirectory. These optional searches are outside the frozen replay.
