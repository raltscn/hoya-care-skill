"""Pure calculation helpers for Hoya care; values are not prescriptions."""
import argparse
import json
import math

def checked(value, name, lo=0, hi=math.inf, strict=False):
    value = float(value)
    if not math.isfinite(value) or value < lo or value > hi or (strict and value == lo):
        raise ValueError(f"{name} outside valid range")
    return value

def es(temp):
    t = checked(temp, "temperature C", -20, 60)
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))

def vpd(air, rh, leaf=None):
    rh = checked(rh, "RH percent", 0, 100)
    sat = es(air)
    actual = sat * rh / 100
    result = {"air_vpd_kpa": sat - actual, "actual_vapor_kpa": actual}
    if leaf is not None:
        result["leaf_vpd_kpa"] = es(leaf) - actual
        result["potential_condensation"] = result["leaf_vpd_kpa"] <= 0
    return result

def target_rh(air, leaf, target):
    target = checked(target, "target kPa", 0)
    rh = 100 * (es(leaf) - target) / es(air)
    return {"required_rh_pct": rh, "feasible": 0 <= rh <= 100}

def light(hours, ppfd=None, lux=None, factor=65):
    hours = checked(hours, "hours", 0, 24)
    factor = checked(factor, "white LED lux per PPFD", 0, strict=True)
    if (ppfd is None) == (lux is None):
        raise ValueError("provide exactly one of PPFD or lux")
    if ppfd is None:
        ppfd = checked(lux, "lux") / factor
    else:
        ppfd = checked(ppfd, "PPFD")
    return {"ppfd_umol_m2_s": ppfd, "approx_white_led_lux": ppfd * factor,
            "dli_mol_m2_day": ppfd * hours * 0.0036, "lux_per_ppfd": factor}

def liquid(npk, dilution, liters):
    if len(npk) != 3:
        raise ValueError("NPK requires three percentages")
    n, p, k = [checked(v, "label percentage", 0, 100) for v in npk]
    if n + p + k > 100:
        raise ValueError("NPK label sum exceeds 100")
    dilution = checked(dilution, "dilution", 0, strict=True)
    liters = checked(liters, "water liters", 0, strict=True)
    concentration = 1000 / dilution
    n, p, k = [concentration * x * 10 for x in (n, p, k)]
    result = {"fertilizer_g_l": concentration, "fertilizer_g": concentration * liters,
              "n_ppm": n, "p2o5_ppm": p, "k2o_ppm": k, "p_ppm": p * 0.436,
              "k_ppm": k * 0.830, "total_n_mg": n * liters}
    if not all(math.isfinite(x) for x in result.values()):
        raise ValueError("calculation overflow")
    return result

def crf(substrate_ml, rate, n):
    volume = checked(substrate_ml, "substrate mL", 0, strict=True)
    rate = checked(rate, "g/L substrate")
    n = checked(n, "N percentage", 0, 100)
    grams = volume / 1000 * rate
    total = grams * n * 10
    if not math.isfinite(total) or not math.isfinite(grams):
        raise ValueError("calculation overflow")
    return {"granules_g": grams, "total_contained_n_mg": total}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("vpd")
    p.add_argument("--air", type=float, required=True)
    p.add_argument("--rh", type=float, required=True)
    p.add_argument("--leaf", type=float)
    p = sub.add_parser("rh")
    for name in ("air", "leaf", "target"):
        p.add_argument("--" + name, type=float, required=True)
    p = sub.add_parser("light")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--ppfd", type=float)
    g.add_argument("--lux", type=float)
    p.add_argument("--hours", type=float, required=True)
    p.add_argument("--factor", type=float, default=65)
    p = sub.add_parser("liquid")
    p.add_argument("--npk", type=float, nargs=3, required=True)
    p.add_argument("--dilution", type=float, required=True)
    p.add_argument("--liters", type=float, required=True)
    p = sub.add_parser("crf")
    p.add_argument("--substrate-ml", type=float, required=True)
    p.add_argument("--rate", type=float, required=True)
    p.add_argument("--n", type=float, required=True)
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    try:
        result = {"vpd": vpd, "rh": target_rh, "light": light,
                  "liquid": liquid, "crf": crf}[command](**args)
        print(json.dumps(result, allow_nan=False, indent=2))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    return 0

if __name__ == "__main__":
    main()
