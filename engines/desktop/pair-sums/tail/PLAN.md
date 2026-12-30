# Desktop CPU fallback pilot

The synthetic target is one dense, 64-coordinate attention head with finite BF16 Q, K and V, exact logit scale 1, final BF16 delivery and relative Euclidean error at most 1/10. Full reads only. No raw models, producer execution, CUDA, device claims or external services. All work runs in this directory on one CPU thread.

Before running, select five synthetic K/V blocks of 8,196 tokens and seven queries in groups of 1,1,2,1,2. Use new PCG64 seeds 7011300 through 7011304 for a signed block, low scores, cancellation, peaked scores and mixed magnitudes. Charge a separate full-size impossible positive tail. Include tiny boundary, subnormal, huge-gap, zero, malformed and cancellation controls. Test all delivered vectors against a separate outward oracle. Any wrong certified vector is a failure. A HOLD supplies no delivery.

Compare an exact integer fixed-point three-table interval path against a rigorous bitwise interval ladder, and include a fast unchecked NumPy dense control. Log startup, K/V preparation, mixed attempts, a complete cold pass, all failed attempts and decisions. These are offline replay costs, excluding disk, GPU, model execution and process launch. No inference about Cobalt's hardware.
