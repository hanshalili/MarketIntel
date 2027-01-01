select symbol, day
from {{ ref('daily_metrics') }}
group by symbol, day
having count(*) > 1
