"""9П78-1 «Искандер-М»: общий корпус, две стрелы с ракетами."""
from arms import *
def build(): tel.build(); arms('m')
def pose(o, k, both=False):
    """k 0…1: походное положение → крыша и дверь открыты (0,3) → левая ракета вертикально; both: подняты обе."""
    r = min(1, k / .3); k1 = max(0, (k - .3) / .7); q = (r, r if both else 0); pose_body(o, q, q, min(1, k * 4)); pose_arms(o, (math.pi / 2 * k1, math.pi / 2 * k1 if both else 0))
