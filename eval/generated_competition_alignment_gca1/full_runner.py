"""GCA1 approved full diagnostic: keep native Arrow import before Torch."""
import pandas
import pyarrow
import torch
import full_common
full_common.setup()
import full_runtime

if __name__=='__main__':full_runtime.run()

