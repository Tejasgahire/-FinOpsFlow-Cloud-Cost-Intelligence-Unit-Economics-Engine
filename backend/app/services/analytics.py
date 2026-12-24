from database.duckdb_manager import DuckDBManager


def get_provider_cost_summary():
    db = DuckDBManager()

    try:
        query = """
            WITH provider_costs AS (
                SELECT
                    'AWS' AS provider,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            ),

            provider_summary AS (
                SELECT
                    provider,
                    COUNT(*) AS total_records,
                    SUM(CASE WHEN cost > 0 THEN cost ELSE 0 END)
                        AS positive_cost,
                    SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                        AS negative_cost,
                    SUM(cost) AS net_cost
                FROM provider_costs
                GROUP BY provider
            )

            SELECT
                provider,
                total_records,
                positive_cost,
                negative_cost,
                net_cost,
                ROUND(
                    net_cost * 100.0 /
                    NULLIF(SUM(net_cost) OVER (), 0),
                    2
                ) AS spending_percentage
            FROM provider_summary
            ORDER BY net_cost DESC;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "total_records": row[1],
                "positive_cost": float(row[2]),
                "negative_cost": float(row[3]),
                "net_cost": float(row[4]),
                "spending_percentage": float(row[5])
            }
            for row in results
        ]

    finally:
        db.close()
def get_service_cost_breakdown():
    db = DuckDBManager()

    try:
        query = """
            WITH service_costs AS (
                SELECT
                    'AWS' AS provider,
                    x_aws_service_name AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_product_name AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            ),

            service_summary AS (
                SELECT
                    provider,
                    service,
                    COUNT(*) AS total_records,
                    SUM(CASE WHEN cost > 0 THEN cost ELSE 0 END)
                        AS positive_cost,
                    SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                        AS negative_cost,
                    SUM(cost) AS net_cost
                FROM service_costs
                GROUP BY provider, service
            )

            SELECT
                provider,
                service,
                total_records,
                positive_cost,
                negative_cost,
                net_cost,
                ROUND(
                    net_cost * 100.0 /
                    NULLIF(SUM(net_cost) OVER (PARTITION BY provider), 0),
                    2
                ) AS spending_percentage
            FROM service_summary
            ORDER BY provider, net_cost DESC;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "service": row[1],
                "total_records": row[2],
                "positive_cost": float(row[3]),
                "negative_cost": float(row[4]),
                "net_cost": float(row[5]),
                "spending_percentage": float(row[6])
            }
            for row in results
        ]

    finally:
        db.close()
def get_daily_cost_trends():
    db = DuckDBManager()

    try:
        query = """
            WITH daily_costs AS (
                SELECT
                    'AWS' AS provider,
                    CAST(x_aws_charge_period_start AS DATE) AS usage_date,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL
                  AND x_aws_charge_period_start IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_date AS usage_date,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
                  AND x_azure_date IS NOT NULL
            )

            SELECT
                provider,
                usage_date,
                COUNT(*) AS total_records,
                SUM(CASE WHEN cost > 0 THEN cost ELSE 0 END)
                    AS positive_cost,
                SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                    AS negative_cost,
                SUM(cost) AS net_cost
            FROM daily_costs
            GROUP BY provider, usage_date
            ORDER BY provider, usage_date;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "usage_date": row[1].isoformat(),
                "total_records": row[2],
                "positive_cost": float(row[3]),
                "negative_cost": float(row[4]),
                "net_cost": float(row[5])
            }
            for row in results
        ]

    finally:
        db.close()
def get_negative_cost_summary():
    db = DuckDBManager()

    try:
        query = """
            WITH provider_costs AS (
                SELECT
                    'AWS' AS provider,
                    x_aws_service_name AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_meter_category AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            )

            SELECT
                provider,
                COUNT(*) AS total_records,
                COUNT(*) FILTER (WHERE cost < 0)
                    AS negative_records,
                SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                    AS total_negative_cost,
                COUNT(DISTINCT service) FILTER (WHERE cost < 0)
                    AS affected_services,
                ROUND(
                    COUNT(*) FILTER (WHERE cost < 0) * 100.0
                    / NULLIF(COUNT(*), 0),
                    2
                ) AS negative_record_percentage
            FROM provider_costs
            GROUP BY provider
            ORDER BY provider;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "total_records": row[1],
                "negative_records": row[2],
                "total_negative_cost": float(row[3]),
                "affected_services": row[4],
                "negative_record_percentage": float(row[5])
            }
            for row in results
        ]

    finally:
        db.close()
def get_top_spending_services(top_n=10):
    if not isinstance(top_n, int) or top_n <= 0:
        raise ValueError("top_n must be a positive integer.")

    db = DuckDBManager()

    try:
        query = """
            WITH service_costs AS (
                SELECT
                    'AWS' AS provider,
                    x_aws_service_name AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_product_name AS service,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            ),

            service_summary AS (
                SELECT
                    provider,
                    service,
                    COUNT(*) AS total_records,
                    SUM(cost) AS net_cost
                FROM service_costs
                GROUP BY provider, service
            ),

            ranked_services AS (
                SELECT
                    *,
                    ROW_NUMBER() OVER (
                        PARTITION BY provider
                        ORDER BY net_cost DESC
                    ) AS service_rank
                FROM service_summary
            )

            SELECT
                provider,
                service,
                total_records,
                net_cost,
                service_rank
            FROM ranked_services
            WHERE service_rank <= ?
            ORDER BY provider, service_rank;
        """

        results = db.execute_query(query, [top_n]).fetchall()

        return [
            {
                "provider": row[0],
                "service": row[1],
                "total_records": row[2],
                "net_cost": float(row[3]),
                "rank": row[4]
            }
            for row in results
        ]

    finally:
        db.close()
def get_region_cost_breakdown():
    db = DuckDBManager()

    try:
        query = """
            WITH regional_costs AS (
                SELECT
                    'AWS' AS provider,
                    x_aws_region_name AS region,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_resource_location AS region,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            )

            SELECT
                provider,
                COALESCE(region, 'Unknown') AS region,
                COUNT(*) AS total_records,
                SUM(cost) AS net_cost,
                SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                    AS negative_cost
            FROM regional_costs
            GROUP BY provider, region
            ORDER BY provider, net_cost DESC;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "region": row[1],
                "total_records": row[2],
                "net_cost": float(row[3]),
                "negative_cost": float(row[4])
            }
            for row in results
        ]

    finally:
        db.close()
def get_cost_category_breakdown():
    db = DuckDBManager()

    try:
        query = """
            WITH category_costs AS (
                SELECT
                    'AWS' AS provider,
                    x_aws_service_category AS category,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_aws_provider_name IS NOT NULL

                UNION ALL

                SELECT
                    'Azure' AS provider,
                    x_azure_meter_category AS category,
                    BilledCost AS cost
                FROM focus_normalized
                WHERE x_azure_product_name IS NOT NULL
            )

            SELECT
                provider,
                COALESCE(category, 'Unknown') AS category,
                COUNT(*) AS total_records,
                SUM(cost) AS net_cost,
                SUM(CASE WHEN cost > 0 THEN cost ELSE 0 END)
                    AS positive_cost,
                SUM(CASE WHEN cost < 0 THEN cost ELSE 0 END)
                    AS negative_cost
            FROM category_costs
            GROUP BY provider, category
            ORDER BY provider, net_cost DESC;
        """

        results = db.fetch_all(query)

        return [
            {
                "provider": row[0],
                "category": row[1],
                "total_records": row[2],
                "net_cost": float(row[3]),
                "positive_cost": float(row[4]),
                "negative_cost": float(row[5])
            }
            for row in results
        ]

    finally:
        db.close()