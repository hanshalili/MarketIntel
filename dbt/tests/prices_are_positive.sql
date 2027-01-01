select * from {{ source('marketintel', 'prices') }} where close <= 0
