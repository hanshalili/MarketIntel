{{ config(materialized='table') }}
-- One row for each stock and trading day, with every number that the page shows.

with returns as (
    select
        *,
        adjusted_close / lag(adjusted_close) over (partition by symbol order by day) - 1
            as daily_return
    from {{ ref('adjusted_prices') }}
),

history as (
    select
        *,
        row_number() over by_day as days_so_far,
        avg(adjusted_close) over last_20 as average_20,
        avg(adjusted_close) over last_50 as average_50,
        stddev_samp(daily_return) over last_20 * sqrt(252) as volatility,
        adjusted_close / max(adjusted_close) over last_year - 1 as drawdown
    from returns
    window
        by_day as (partition by symbol order by day),
        last_20 as (by_day rows between 19 preceding and current row),
        last_50 as (by_day rows between 49 preceding and current row),
        last_year as (by_day rows between 251 preceding and current row)
),

-- Comparing stocks is only fair from the first day on which all of them have a price.
shared_start as (
    select max(first_day) as day
    from (select min(day) as first_day from returns group by symbol) as first_days
),

compared as (
    select
        history.*,
        history.adjusted_close / first_price.adjusted_close - 1 as growth
    from history
    cross join shared_start
    inner join returns as first_price
        on history.symbol = first_price.symbol and shared_start.day = first_price.day
    where history.day >= shared_start.day
),

benchmark as (
    select compared.day, compared.growth
    from compared
    inner join {{ ref('stocks') }} as stocks on compared.symbol = stocks.symbol
    where stocks.is_benchmark
)

select
    compared.symbol,
    compared.day,
    compared.close,
    compared.adjusted_close,
    compared.daily_return,
    compared.growth,
    compared.growth - benchmark.growth as growth_over_benchmark,
    -- An average of fewer days than its name says would be a different number.
    case when compared.days_so_far >= 20 then compared.average_20 end as average_20,
    case when compared.days_so_far >= 50 then compared.average_50 end as average_50,
    case when compared.days_so_far > 20 then compared.volatility end as volatility,
    compared.drawdown
from compared
left join benchmark on compared.day = benchmark.day
