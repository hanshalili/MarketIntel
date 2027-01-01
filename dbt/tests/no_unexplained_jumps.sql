-- A price that moves by more than 30% in a day is almost always a split that is missing in
-- seeds/splits.csv. If it is a real move, add that day there with 1 as shares_for_one.

select metrics.symbol, metrics.day, metrics.close, metrics.daily_return
from {{ ref('daily_metrics') }} as metrics
left join {{ ref('splits') }} as splits
    on metrics.symbol = splits.symbol and metrics.day = splits.day
where abs(metrics.daily_return) > 0.3 and splits.day is null
