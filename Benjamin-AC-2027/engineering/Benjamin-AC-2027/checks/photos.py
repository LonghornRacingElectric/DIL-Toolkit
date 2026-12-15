from session import *


def photo(num, mode=None, lag=0.43):
    x = read()
    assert x["pid"] in sessions() and not x["clean"]
    lab = Lab()
    a = lab.a
    for j in range(80):
        if a[0] == 2741 and a[4] > 0 and a[1] > 80 and not a[2]:
            break
        time.sleep(0.2)
    assert a[0] == 2741
    if isinstance(mode, tuple) or isinstance(mode, list):
        a[14:21] = mode
        a[10] = 7
    elif mode is not None:
        a[11] = max(0, mode)
        a[10] = 3 if mode < 0 else 8
    time.sleep(lag)
    target = APP / ("frame_" + str(num) + (".jpg" if num >= 500 else ".png"))
    assert not target.exists()
    a[12] = num
    a[13] = 0
    a[10] = 6
    for j in range(160):
        if a[13] != 0 or (target.exists() and target.stat().st_size > 0):
            break
        time.sleep(0.1)
    time.sleep(0.15)
    print(
        "frame",
        num,
        "signal",
        a[13],
        "data",
        target.stat().st_size if target.exists() else None,
        flush=True,
    )
    return target


if __name__ == "__main__":
    for j in sys.argv[1:]:
        key, option = j.split(":")
        photo(int(key), list(map(float, option.split(","))) if "," in option else int(option))
