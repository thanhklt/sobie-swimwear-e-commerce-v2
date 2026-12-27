from datetime import UTC, datetime, timedelta
from uuid import uuid4


# UC-28 AC-15: Chiến dịch mới nằm cuối
def test_uc28_ac15_new_campaign_is_last(pr25):
    suffix = uuid4().hex
    names = {label: f"UC-28 AC-15 {suffix} {label}" for label in "ABCD"}
    client = pr25.staff_client()
    try:
        for label, order_no, start_days in (("A", 2, 1), ("B", 3, 2), ("C", 1, 3)):
            pr25.sql("""
                INSERT INTO promotion.campaign (
                    campaign_id, campaign_name, campaign_budget_amount,
                    campaign_start_date, campaign_end_date, campaign_display_order_no
                )
                SELECT 'CD-' || suffix, $1, 10000000,
                       now() - make_interval(days => $2), now() + interval '10 days', $3
                FROM generate_series(9000, 9990) AS suffix
                WHERE NOT EXISTS (SELECT 1 FROM promotion.campaign WHERE campaign_id = 'CD-' || suffix)
                LIMIT 1 RETURNING campaign_key
            """, names[label], start_days, order_no)[0]
        today = datetime.now(UTC).astimezone().date()
        response = client.post(
            "/portal/promotion/campaigns/new",
            headers=pr25.origin,
            data={
                "campaign_name": names["D"],
                "budget_amount": "10000000",
                "start_date": (today - timedelta(days=30)).isoformat(),
                "end_date": (today + timedelta(days=10)).isoformat(),
            },
        )
        assert response.status_code == 303
        ordered = pr25.sql("""
            SELECT campaign_name FROM promotion.campaign
            WHERE campaign_name = ANY($1::text[]) ORDER BY campaign_display_order_no
        """, list(names.values()))
        assert [row[0] for row in ordered] == [names[label] for label in "CABD"]
    finally:
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_name = ANY($1::text[])", list(names.values()))
