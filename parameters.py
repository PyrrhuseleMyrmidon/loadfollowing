"""  30 nov.
1 group en Energie 
6 groups neutron retardés """
from dataclasses import dataclass
import numpy as np


@dataclass
class ReactorParameters:

    # Nominal reactor power
    P_nom: float = 100e6       # Wth

    # Point kinetics
    Lambda: float = 2.0e-5     # s
    beta_i: tuple = (
        0.000215,
        0.001424,
        0.001274,
        0.002568,
        0.000748,
        0.000273
    )

    lambda_i: tuple = (
        0.0124,
        0.0305,
        0.111,
        0.301,
        1.14,
        3.01
    )

    # Reference temperatures
    Tf0: float = 900.0         # K, mean fuel temperature
    Tm0: float = 580.0         # K, moderator temperature

    # Reactivity feedback coefficients
    alpha_D: float = -2.0e-5   # delta rho / K
    alpha_M: float = -1.0e-4   # delta rho / K

    # Thermal response
    tau_f: float = 0.000215        # s
    tau_m: float = 0.000215       # s

    K_f: float = 250.0         # K, per unit relative power
    K_m: float = 30.0          # K, per unit relative power
    
    # PI controller
    Kp: float = 0.01
    Ki: float = 0.0001

    # Reactivity actuator
    rho_max: float = 500e-5       # +/- 500 pcm
    rho_rate_max: float = 20e-5   # 20 pcm/s
    tau_actuator: float = 0.000215  # seconds


    @property
    def beta(self):
        return sum(self.beta_i)


def load_parameters():
    return ReactorParameters()


def validate_parameters(p):

    assert p.P_nom > 0
    assert p.Lambda > 0
    assert len(p.beta_i) == 6
    assert len(p.lambda_i) == 6
    assert all(x > 0 for x in p.beta_i)
    assert all(x > 0 for x in p.lambda_i)
    assert p.beta > 0

    return True


if __name__ == "__main__":

    params = load_parameters()
    validate_parameters(params)

    print("Reactor parameters loaded.")
    print(f"Nominal power: {params.P_nom / 1e6:.1f} MWth")
    print(f"Total delayed neutron fraction: {params.beta:.5f}")
