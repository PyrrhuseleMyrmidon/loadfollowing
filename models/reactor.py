
import numpy as np
from scipy.integrate import solve_ivp


def reactivity_feedback(Tf, Tm, params):

    rho_D = params.alpha_D * (Tf - params.Tf0)
    rho_M = params.alpha_M * (Tm - params.Tm0)

    return rho_D + rho_M


def reactor_equations(t, y, params, power_reference):

    # State variables
    n = y[0]
    C = y[1:7]

    Tf = y[7]
    Tm = y[8]

    integral_error = y[9]
    rho_act = y[10]

    beta_i = np.array(params.beta_i)
    lambda_i = np.array(params.lambda_i)

    beta = params.beta

    # Power reference and tracking error
    p_ref = power_reference(t)
    error = p_ref - n

    # PI controller
    rho_unsaturated = (
        params.Kp * error
        + params.Ki * integral_error
    )

    rho_command = np.clip(
        rho_unsaturated,
        -params.rho_max,
        params.rho_max
    )

    # Anti-windup: stop integrating when saturation
    # would drive the controller further into saturation
    saturated_high = rho_unsaturated > params.rho_max
    saturated_low = rho_unsaturated < -params.rho_max

    if (
        (not saturated_high and not saturated_low)
        or (saturated_high and error < 0)
        or (saturated_low and error > 0)
    ):
        d_integral = error
    else:
        d_integral = 0.0

    # Reactivity actuator: first-order response with
    # a maximum rate of reactivity change
    rho_act_rate = (
        rho_command - rho_act
    ) / params.tau_actuator

    rho_act_rate = np.clip(
        rho_act_rate,
        -params.rho_rate_max,
        params.rho_rate_max
    )

    # Total reactivity
    rho_feedback = reactivity_feedback(
        Tf, Tm, params
    )

    rho_total = rho_act + rho_feedback

    # Point kinetics
    dn_dt = (
        (rho_total - beta) / params.Lambda
    ) * n + np.sum(lambda_i * C)

    dC_dt = (
        beta_i / params.Lambda
    ) * n - lambda_i * C

    # Simplified thermal response
    Tf_eq = params.Tf0 + params.K_f * (n - 1.0)
    Tm_eq = params.Tm0 + params.K_m * (n - 1.0)

    dTf_dt = (
        Tf_eq - Tf
    ) / params.tau_f

    dTm_dt = (
        Tm_eq - Tm
    ) / params.tau_m

    return np.concatenate((
        [dn_dt],
        dC_dt,
        [
            dTf_dt,
            dTm_dt,
            d_integral,
            rho_act_rate
        ]
    ))


def initial_conditions(params):

    beta_i = np.array(params.beta_i)
    lambda_i = np.array(params.lambda_i)

    n0 = 1.0

    # Equilibrium precursor concentrations
    C0 = (
        beta_i / (params.Lambda * lambda_i)
    ) * n0

    Tf0 = params.Tf0
    Tm0 = params.Tm0

    integral0 = 0.0
    rho_act0 = 0.0

    return np.concatenate((
        [n0],
        C0,
        [
            Tf0,
            Tm0,
            integral0,
            rho_act0
        ]
    ))



def simulate_reactor(
    params,
    power_reference,
    t_end=600.0,
    dt=0.5,
    breakpoints=None
):

    y = initial_conditions(params)

    # Define integration boundaries
    if breakpoints is None:
        boundaries = [0.0, t_end]
    else:
        boundaries = sorted(set(
            [0.0, t_end] +
            [
                float(x)
                for x in breakpoints
                if 0.0 < x < t_end
            ]
        ))

    all_t = []
    all_y = []

    for start, end in zip(
        boundaries[:-1],
        boundaries[1:]
    ):

        # Build a strictly increasing time grid
        n_steps = int(np.ceil((end - start) / dt))

        t_eval = np.linspace(
            start,
            end,
            n_steps + 1
        )

        # Remove any possible floating-point duplicates
        t_eval = np.unique(t_eval)

        if len(t_eval) < 2 or np.any(np.diff(t_eval) <= 0):
            raise ValueError(
                f"Invalid time grid between {start} and {end}"
            )

        solution = solve_ivp(
            fun=lambda t, y: reactor_equations(
                t, y, params, power_reference
            ),
            t_span=(start, end),
            y0=y,
            t_eval=t_eval,
            method="Radau",
            max_step=dt,
            rtol=1e-8,
            atol=1e-10
        )

        if not solution.success:
            raise RuntimeError(solution.message)

        # Avoid duplicating the shared boundary point
        if all_t:
            all_t.extend(solution.t[1:])
            all_y.extend(solution.y[:, 1:].T)
        else:
            all_t.extend(solution.t)
            all_y.extend(solution.y.T)

        # Transfer final state to the next integration segment
        y = solution.y[:, -1]

    t = np.asarray(all_t)
    y = np.asarray(all_y).T

    n = y[0]
    C = y[1:7]

    Tf = y[7]
    Tm = y[8]

    integral_error = y[9]
    rho_act = y[10]

    P_th = params.P_nom * n

    p_ref = np.array([
        power_reference(ti) for ti in t
    ])

    rho_feedback = np.array([
        reactivity_feedback(Tf[i], Tm[i], params)
        for i in range(len(t))
    ])

    rho_total = rho_act + rho_feedback

    return {
        "time": t,
        "neutron_population": n,
        "precursors": C,
        "fuel_temperature": Tf,
        "moderator_temperature": Tm,
        "thermal_power": P_th,
        "power_reference": p_ref * params.P_nom,
        "tracking_error": p_ref - n,
        "integral_error": integral_error,
        "actuator_reactivity": rho_act,
        "feedback_reactivity": rho_feedback,
        "total_reactivity": rho_total
    }
