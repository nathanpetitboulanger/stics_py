"""Échelles de couleurs fixes pour rendre les graphiques comparables entre runs."""

from __future__ import annotations

import os
from collections.abc import Iterable

DEFAULT_RANGES: dict[str, tuple[float, float]] = {
    # Rendement / biomasse
    "grain_yield_0pct_t_ha": (0.0, 8.0),
    "grain_yield_Xpct_t_ha": (0.0, 12.0),
    "aerial_biomass_0pct_t_ha": (0.0, 25.0),
    "senescent_biomass_t_ha": (0.0, 10.0),
    "harvest_index": (0.0, 0.7),
    # Composantes et azote
    "nb_grains_m2": (0.0, 6000.0),
    "grain_weight_g": (0.0, 0.6),
    "dry_matter_content_pct_FW": (0.0, 100.0),
    "plant_density_m2": (0.0, 80.0),
    "nb_emerged_leaves": (0.0, 30.0),
    "N_crop_kg_ha": (0.0, 350.0),
    "N_grains_kg_ha": (0.0, 250.0),
    "N_roots_kg_ha": (0.0, 80.0),
    "N_content_whole_pct_DM": (0.0, 8.0),
    "N_conc_grains_pct_DM": (0.0, 8.0),
    "protein_content_pct_DM": (0.0, 60.0),
    "N_fertiliser_efficiency": (0.0, 2.0),
    # Eau / climat
    "nb_hot_cold_days": (0.0, 120.0),
    "frost_damage_before_amf_pct": (0.0, 100.0),
    "frost_damage_after_amf_pct": (0.0, 100.0),
    "cum_etmax_mm": (0.0, 900.0),
    "cum_aet_mm": (0.0, 900.0),
    "cum_transp_mm": (0.0, 700.0),
    "cum_evap_mm": (0.0, 500.0),
    "cum_rain_irrig_mm": (0.0, 1000.0),
    "water_reserve_used_mm": (0.0, 300.0),
    "max_rooting_depth_cm": (0.0, 250.0),
    # Phénologie / durée / degrés-jours
    "cycle_length_days": (0.0, 220.0),
    "date_flo_doy": (1.0, 366.0),
    "date_mat_doy": (1.0, 366.0),
    "duree_semis_floraison": (0.0, 180.0),
    "duree_floraison_maturite": (0.0, 120.0),
    "cumunits_flo": (0.0, 2000.0),
    "cumunits_mat": (0.0, 3000.0),
    "growth_rate_mg_m2_j": (0.0, 500.0),
    "swfac_after_floraison": (0.0, 120.0),
}

STRESS_RANGES: dict[str, tuple[float, float]] = {
    "swfac": (0.0, 1.0),
    "turfac": (0.0, 1.0),
    "inns": (0.0, 1.0),
    "exofac": (0.0, 1.0),
    "etr_etm": (0.0, 1.2),
    "etm_etr": (0.0, 2.5),
    "tcult_tair": (-5.0, 10.0),
}


def _env_key(var_name: str) -> str:
    return "STICS_COLOR_RANGE_" + "".join(
        c if c.isalnum() else "_" for c in var_name.upper()
    )


def _from_env(var_name: str) -> tuple[float, float] | None:
    raw = os.getenv(_env_key(var_name))
    if not raw:
        return None
    try:
        vmin, vmax = (float(x.strip()) for x in raw.split(",", maxsplit=1))
    except ValueError as exc:
        raise ValueError(
            f"Échelle couleur invalide pour {_env_key(var_name)}={raw!r}. "
            "Format attendu: min,max"
        ) from exc
    if vmin >= vmax:
        raise ValueError(f"Échelle couleur invalide pour {var_name}: min >= max")
    return vmin, vmax


def get_color_range(var_name: str) -> tuple[float, float] | None:
    """Retourne une échelle fixe, surchargeable par variable d'environnement.

    Exemple: ``STICS_COLOR_RANGE_GRAIN_YIELD_0PCT_T_HA=0,10``.
    """
    env_range = _from_env(var_name)
    if env_range is not None:
        return env_range
    if var_name in DEFAULT_RANGES:
        return DEFAULT_RANGES[var_name]
    for token, value_range in STRESS_RANGES.items():
        if token in var_name:
            return value_range
    return None


def finite_min_max(values: Iterable[float]) -> tuple[float, float] | None:
    """Fallback explicite si aucune échelle fixe n'est définie."""
    finite = [float(v) for v in values if v == v]
    if not finite:
        return None
    return min(finite), max(finite)
