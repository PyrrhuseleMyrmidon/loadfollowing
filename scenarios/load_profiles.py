#pente 20%
# def power_reference(t):
#     """
#     Normalized reactor power demand.
#     Returns a value between 0 and 1.
#     """
# 
#     # Initial operation at 100%
#     if t < 100:
#         return 1.0
# 
#     # Ramp down: 100% -> 80%
#     elif t < 160:
#         return 1.0 - 0.20 * (t - 100) / 60
# 
#     # Hold at 80%
#     elif t < 300:
#         return 0.80
# 
#     # Ramp up: 80% -> 100%
#     elif t < 360:
#         return 0.80 + 0.20 * (t - 300) / 60
# 
#     # Return to nominal power
#     else:
#         return 1.0
# 
# 
# BREAKPOINTS = [0, 100, 160, 300, 360, 600]

# etude de sensibilité ramp rate
def load_following_profile(t, ramp_rate):
    """
    PWR load-following reference profile.

    Parameters
    ----------
    t : float
        Time [s]
    ramp_rate : float
        Power ramp rate [%/min]

    Returns
    -------
    float
        Normalized power reference
    """

    P_initial = 1.0
    P_final = 0.8

    t_start = 100.0
    plateau_duration = 140.0

    # Duration of a 20 percentage-point ramp
    ramp_duration = 20.0 / ramp_rate * 60.0

    t_down_end = t_start + ramp_duration
    t_up_start = t_down_end + plateau_duration
    t_up_end = t_up_start + ramp_duration

    if t < t_start:
        return P_initial

    elif t < t_down_end:
        progress = (t - t_start) / ramp_duration
        return P_initial - 0.2 * progress

    elif t < t_up_start:
        return P_final

    elif t < t_up_end:
        progress = (t - t_up_start) / ramp_duration
        return P_final + 0.2 * progress

    else:
        return P_initial


ramp_rates = [5, 10, 15, 20]

simulation_end = 800.0
