"""
Cac kich ban duong di BO SUNG (kho hon default_world). File nay chi them moi, khong sua
navigation.py: dung lai World/Obstacle/plan_path co san, chon theo ten qua get_course().

    dense        - 9 vat can day, xen ke sat nhau, phai ngoang ngoeo lien tuc
    narrow_gate  - hai cong hep (khe ~0.85 m) lech ve hai phia, phai re gap
    serpentine   - 3 buc tuong luan phien chua loi di o hai dau -> duong ran ri
    blocked      - dai duong chan kin (khong co duong, de thu NO_PATH)

Dai duong van la 8 m x 2.4 m, robot cach vat can >= 0.30 m (ROBOT_RADIUS).
"""

from humanoid_sim.navigation import Obstacle, World


def dense_course() -> World:
    xs = [-6.5, -5.85, -5.2, -4.55, -3.9, -3.25, -2.6, -1.95]
    obs = []
    for i, x in enumerate(xs):
        if i % 2 == 0:
            obs.append(Obstacle("circle", x, 0.50, (0.22,)))
        else:
            obs.append(Obstacle("box", x, -0.50, (0.2, 0.26)))
    return World(obstacles=obs)

def narrow_gate_course() -> World:
    # moi cong = 2 thung xep doc theo y, chua 1 khe ~0.9 m (robot can >= 0.6 m)
    return World(obstacles=[
        Obstacle("box", -5.6, 0.50, (0.15, 0.55)),      # cong 1: khe o phia y am
        Obstacle("box", -5.6, -0.95, (0.15, 0.17)),
        Obstacle("box", -3.4, -0.50, (0.15, 0.55)),     # cong 2: khe o phia y duong
        Obstacle("box", -3.4, 0.95, (0.15, 0.17)),
        Obstacle("circle", -4.5, 0.0, (0.25,)),         # vat can giua hai cong
        Obstacle("box", -1.8, 0.45, (0.15, 0.50)),      # cong 3: khe phia y am
        Obstacle("box", -1.8, -0.95, (0.15, 0.17)),
    ])


def serpentine_course() -> World:
    return World(obstacles=[
        Obstacle("box", -6.0, -0.40, (0.12, 0.60)),     # tuong 1: chua loi di phia y duong
        Obstacle("box", -4.4, 0.40, (0.12, 0.60)),      # tuong 2: chua loi di phia y am
        Obstacle("box", -2.8, -0.40, (0.12, 0.60)),     # tuong 3: chua loi di phia y duong
        Obstacle("circle", -1.6, -0.60, (0.22,)),
    ])


def blocked_course() -> World:
    w = World(obstacles=[
        Obstacle("circle", -5.8, 0.45, (0.22,)),
        Obstacle("box", -4.4, -0.50, (0.28, 0.30)),
    ])
    w.obstacles += [Obstacle("box", -3.2, y, (0.2, 0.42)) for y in (-0.8, 0.0, 0.8)]
    return w


COURSES = {
    "dense": dense_course,
    "narrow_gate": narrow_gate_course,
    "serpentine": serpentine_course,
    "blocked": blocked_course,
}


def get_course(name: str) -> World:
    if name not in COURSES:
        raise KeyError(f"Khong co ban do '{name}'. Cac ban do bo sung: {', '.join(COURSES)}")
    return COURSES[name]()

