import narwhals as nw
from narwhals.typing import FrameT


@nw.narwhalify
def query(nation_ds: FrameT, partsupp_ds: FrameT, supplier_ds: FrameT
    ) ->FrameT:
    """TODO: Implement this function"""
    # Join supplier with nation (assuming 'n_nationkey' in nation and 's_nationkey' in supplier)
    supplier_nation = supplier_ds.join(nation_ds, left_on='s_nationkey', right_on='n_nationkey')
    
    # Join the result with partsupp (assuming 'ps_suppkey' in partsupp and 's_suppkey' in supplier)
    result = partsupp_ds.join(supplier_nation, left_on='ps_suppkey', right_on='s_suppkey')
    
    return result
