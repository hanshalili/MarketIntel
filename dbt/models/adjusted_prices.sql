-- Closing prices as if every later split had already happened. After a 4-for-1 split a share costs
-- a quarter of what it did the day before, although nobody lost any money.

select
    prices.symbol,
    prices.day,
    prices.close,
    -- SQL cannot multiply over a group, so this adds up logarithms instead.
    prices.close / coalesce(exp(sum(ln(splits.shares_for_one))), 1) as adjusted_close
from {{ source('marketintel', 'prices') }} as prices
left join {{ ref('splits') }} as splits
    on prices.symbol = splits.symbol and prices.day < splits.day
group by prices.symbol, prices.day, prices.close
