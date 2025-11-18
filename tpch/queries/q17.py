import narwhals as nw
from narwhals.typing import FrameT


@nw.narwhalify
def query(lineitem_ds: FrameT, part_ds: FrameT) ->FrameT:
    """TODO: Implement this function"""
    # Join lineitems with parts
    joined = lineitem_ds.join(part_ds, left_on='l_partkey', right_on='p_partkey')
    
    # Filter for lineitems with quantity > 20
    filtered = joined.filter(joined['l_quantity'] > 20)
    
    # Group by part attributes and calculate aggregates
    result = filtered.group_by(['p_brand', 'p_type', 'p_size']).agg(
        avg_quantity=nw.col('l_quantity').mean(),
        total_price=nw.col('l_extendedprice').sum(),
        count=nw.len()
    )
    
    return result
