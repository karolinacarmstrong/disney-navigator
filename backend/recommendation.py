from data_loader import attractions
from data_loader import shows

from scoring import priority_score
from scoring import area_bonus
from scoring import show_bonus


def recommend(
        park,
        area,
        completed,
        current_time
):

    remaining = attractions[
        attractions["park"] == park
    ]

    remaining = remaining[
        ~remaining["name"].isin(
            completed
        )
    ]

    best_item = None

    best_score = -9999

    for _, item in remaining.iterrows():

        score = 0

        # Prioridade
        score += priority_score(
            item["priority"]
        )

        # Mesma área
        score += area_bonus(
            area,
            item["area"]
        )

        # Procurar shows com o mesmo nome
        show_rows = shows[
            shows["name"] ==
            item["name"]
        ]

        # Bônus de show próximo
        for _, show in show_rows.iterrows():

            score += show_bonus(
                current_time,
                show["hour"]
            )

        # Melhor item encontrado até agora
        if score > best_score:

            best_score = score

            best_item = item

    return {
        "name": best_item["name"],
        "park": best_item["park"],
        "area": best_item["area"],
        "priority": int(
            best_item["priority"]
        ),
        "score": best_score
    }