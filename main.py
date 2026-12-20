# 
# import numpy as np
# import matplotlib.pyplot as plt
# 
# from parameters import (
#     load_parameters,
#     validate_parameters
# )
# 
# from models.reactor import simulate_reactor
# 
# from scenarios.load_profiles import (
#     power_reference,
#     BREAKPOINTS
# )
# 
# 
# def main():
# 
#     params = load_parameters()
#     validate_parameters(params)
# 
#     results = simulate_reactor(
#         params=params,
#         power_reference=power_reference,
#         t_end=600,
#         dt=0.5,
#         breakpoints=BREAKPOINTS
#     )
# 
#     t = results["time"]
# 
#     # Figure 1: Reference vs actual power
#     plt.figure(figsize=(15, 5))
# 
#     plt.plot(
#         t,
#         results["power_reference"] / 1e6,
#         "--",
#         label="Power reference"
#     )
# 
#     plt.plot(
#         t,
#         results["thermal_power"] / 1e6,
#         label="Actual reactor power"
#     )
# 
#     plt.xlabel("Time (s)")
#     plt.ylabel("Thermal power (MWth)")
#     plt.title("Reactor load-following response")
#     plt.legend()
#     plt.grid()
#     plt.tight_layout()
#     plt.savefig("load_following_power.png")
# 
#     # Figure 2: Power tracking error
#     plt.figure(figsize=(15, 5))
# 
#     plt.plot(
#         t,
#         results["tracking_error"] * 100
#     )
# 
#     plt.xlabel("Time (s)")
#     plt.ylabel("Tracking error (%)")
#     plt.title("Power tracking error")
#     plt.grid()
#     plt.tight_layout()
#     plt.savefig("load_following_error.png")
# 
#     # Figure 3: Fuel and moderator temperatures
#     plt.figure(figsize=(15, 5))
# 
#     plt.plot(
#         t,
#         results["fuel_temperature"],
#         label="Fuel temperature"
#     )
# 
#     plt.plot(
#         t,
#         results["moderator_temperature"],
#         label="Moderator temperature"
#     )
# 
#     plt.xlabel("Time (s)")
#     plt.ylabel("Temperature (K)")
#     plt.title("Reactor thermal response")
#     plt.legend()
#     plt.grid()
#     plt.tight_layout()
#     plt.savefig("load_following_temperatures.png")
# 
#     # Figure 4: Reactivity
#     plt.figure(figsize=(15, 5))
# 
#     plt.plot(
#         t,
#         results["actuator_reactivity"] * 1e5,
#         label="Control reactivity"
#     )
# 
#     plt.plot(
#         t,
#         results["feedback_reactivity"] * 1e5,
#         label="Temperature feedback"
#     )
# 
#     plt.plot(
#         t,
#         results["total_reactivity"] * 1e5,
#         label="Total reactivity"
#     )
# 
#     plt.xlabel("Time (s)")
#     plt.ylabel("Reactivity (pcm)")
#     plt.title("Reactivity components")
#     plt.legend()
#     plt.grid()
#     plt.tight_layout()
#     plt.savefig("load_following_reactivity.png")
# 
#     # Numerical indicators
#     power_ref = results["power_reference"]
#     power = results["thermal_power"]
# 
#     tracking_error = power - power_ref
# 
#     print("\n--- LOAD FOLLOWING RESULTS ---")
# 
#     print(
#         "Maximum absolute tracking error:",
#         f"{np.max(np.abs(tracking_error)) / params.P_nom * 100:.3f} %"
#     )
# 
#     print(
#         "Maximum actuator reactivity:",
#         f"{np.max(np.abs(results['actuator_reactivity'])) * 1e5:.2f} pcm"
#     )
# 
#     print(
#         "Minimum reactor power:",
#         f"{np.min(power) / 1e6:.2f} MWth"
#     )
# 
#     print(
#         "Maximum reactor power:",
#         f"{np.max(power) / 1e6:.2f} MWth"
#     )
# 
#     print("\nSimulation completed.")
# 
#     plt.show()
# 
# 
# if __name__ == "__main__":
#     main()





import numpy as np
import matplotlib.pyplot as plt

from parameters import (
    load_parameters,
    validate_parameters
)

from models.reactor import simulate_reactor


# ============================================================
# LOAD FOLLOWING SCENARIOS
# ============================================================

RAMP_RATES = [5, 10, 15, 20]  # % of nominal power per minute

T_START = 100.0              # Start of power reduction (s)
PLATEAU_DURATION = 140.0     # Time at 80% power (s)
T_END = 800.0                # Total simulation time (s)
DT = 0.5                     # Output time step (s)

P_INITIAL = 1.0
P_FINAL = 0.8


# ============================================================
# POWER REFERENCE GENERATOR
# ============================================================

def create_power_profile(ramp_rate):
    """
    Generate a load-following power reference.

    Parameters
    ----------
    ramp_rate : float
        Power ramp rate [%/min]

    Returns
    -------
    power_reference : function
        Normalized power reference as a function of time.

    breakpoints : list
        Times at which the reference changes slope.
    """

    # Duration of a 20 percentage-point power ramp
    ramp_duration = (
        (P_INITIAL - P_FINAL)
        * 100.0 / ramp_rate
        * 60.0
    )

    t_down_start = T_START
    t_down_end = t_down_start + ramp_duration

    t_up_start = t_down_end + PLATEAU_DURATION
    t_up_end = t_up_start + ramp_duration

    def power_reference(t):

        if t < t_down_start:
            return P_INITIAL

        elif t < t_down_end:
            progress = (
                (t - t_down_start) / ramp_duration
            )

            return P_INITIAL - (
                P_INITIAL - P_FINAL
            ) * progress

        elif t < t_up_start:
            return P_FINAL

        elif t < t_up_end:
            progress = (
                (t - t_up_start) / ramp_duration
            )

            return P_FINAL + (
                P_INITIAL - P_FINAL
            ) * progress

        else:
            return P_INITIAL

    breakpoints = [
        t_down_start,
        t_down_end,
        t_up_start,
        t_up_end
    ]

    return power_reference, breakpoints


# ============================================================
# MAIN SIMULATION
# ============================================================

def main():

    params = load_parameters()
    validate_parameters(params)

    results = {}

    print("\n======================================")
    print(" PWR LOAD FOLLOWING - RAMP COMPARISON")
    print("======================================")

    # Run four independent simulations
    for rate in RAMP_RATES:

        print(f"\nRunning simulation: {rate}%/min")

        power_reference, breakpoints = (
            create_power_profile(rate)
        )

        simulation = simulate_reactor(
            params=params,
            power_reference=power_reference,
            t_end=T_END,
            dt=DT,
            breakpoints=breakpoints
        )

        results[rate] = simulation

        print("Simulation completed.")

    # Consistent color for each ramp rate
    colors = {
        5: "tab:blue",
        10: "tab:orange",
        15: "tab:green",
        20: "tab:red"
    }


    # ========================================================
    # FIGURE 1: POWER RESPONSE
    # ========================================================

    plt.figure(figsize=(15, 6))

    for rate, result in results.items():

        t = result["time"]
        color = colors[rate]

        # Power reference
        plt.plot(
            t,
            result["power_reference"] / 1e6,
            linestyle="--",
            color=color,
            alpha=0.65,
            label=f"Reference - {rate}%/min"
        )

        # Actual reactor power
        plt.plot(
            t,
            result["thermal_power"] / 1e6,
            linestyle="-",
            color=color,
            label=f"Actual - {rate}%/min"
        )

    plt.xlabel("Time (s)")
    plt.ylabel("Thermal power (MWth)")
    plt.title("PWR Load Following - Ramp Rate Comparison")
    plt.grid()
    plt.legend(ncol=2)
    plt.tight_layout()
    plt.savefig("comparison_power.png", dpi=300)


    # ========================================================
    # FIGURE 2: POWER TRACKING ERROR
    # ========================================================

    plt.figure(figsize=(15, 6))

    for rate, result in results.items():

        t = result["time"]

        tracking_error = (
            result["thermal_power"]
            - result["power_reference"]
        )

        plt.plot(
            t,
            tracking_error / params.P_nom * 100,
            color=colors[rate],
            label=f"{rate}%/min"
        )

    plt.axhline(0, color="black", linewidth=0.8)

    plt.xlabel("Time (s)")
    plt.ylabel("Tracking error (%)")
    plt.title("Power Tracking Error - Ramp Rate Comparison")
    plt.grid()
    plt.legend()
    plt.tight_layout()
    plt.savefig("comparison_tracking_error.png", dpi=300)


    # ========================================================
    # FIGURE 3: FUEL AND MODERATOR TEMPERATURES
    # ========================================================

    plt.figure(figsize=(15, 6))

    for rate, result in results.items():

        t = result["time"]
        color = colors[rate]

        # Fuel temperature
        plt.plot(
            t,
            result["fuel_temperature"],
            color=color,
            linestyle="-",
            label=f"Fuel - {rate}%/min"
        )

        # Moderator temperature
        plt.plot(
            t,
            result["moderator_temperature"],
            color=color,
            linestyle="--",
            label=f"Moderator - {rate}%/min"
        )

    plt.xlabel("Time (s)")
    plt.ylabel("Temperature (K)")
    plt.title("Reactor Thermal Response - Ramp Rate Comparison")
    plt.grid()
    plt.legend(ncol=2)
    plt.tight_layout()
    plt.savefig("comparison_temperatures.png", dpi=300)


    # ========================================================
    # FIGURE 4: REACTIVITY COMPONENTS
    # ========================================================

    plt.figure(figsize=(15, 6))

    for rate, result in results.items():

        t = result["time"]
        color = colors[rate]

        # Control reactivity
        plt.plot(
            t,
            result["actuator_reactivity"] * 1e5,
            color=color,
            linestyle="-",
            label=f"Control - {rate}%/min"
        )

        # Temperature feedback
        plt.plot(
            t,
            result["feedback_reactivity"] * 1e5,
            color=color,
            linestyle="--",
            label=f"Feedback - {rate}%/min"
        )

        # Total reactivity
        plt.plot(
            t,
            result["total_reactivity"] * 1e5,
            color=color,
            linestyle=":",
            label=f"Total - {rate}%/min"
        )

    plt.axhline(0, color="black", linewidth=0.8)

    plt.xlabel("Time (s)")
    plt.ylabel("Reactivity (pcm)")
    plt.title("Reactivity Components - Ramp Rate Comparison")
    plt.grid()
    plt.legend(ncol=3, fontsize=8)
    plt.tight_layout()
    plt.savefig("comparison_reactivity.png", dpi=300)


    # ========================================================
    # NUMERICAL INDICATORS
    # ========================================================

    print("\n======================================")
    print(" NUMERICAL COMPARISON")
    print("======================================")

    print(
        f"{'Ramp':<12}"
        f"{'Max error (%)':<18}"
        f"{'Max control (pcm)':<22}"
        f"{'Min power (MWth)':<20}"
    )

    for rate, result in results.items():

        power = result["thermal_power"]
        power_ref = result["power_reference"]

        tracking_error = power - power_ref

        max_error = (
            np.max(np.abs(tracking_error))
            / params.P_nom * 100
        )

        max_control = (
            np.max(
                np.abs(result["actuator_reactivity"])
            ) * 1e5
        )

        min_power = np.min(power) / 1e6

        print(
            f"{rate:<12}"
            f"{max_error:<18.3f}"
            f"{max_control:<22.2f}"
            f"{min_power:<20.2f}"
        )

    print("\nAll simulations completed.")

    plt.show()


if __name__ == "__main__":
    main()
