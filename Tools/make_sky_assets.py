"""The dynamic sky's assets (AMishiSky: the clouds' material instance and the stars) in the open editor - a level build makes
them too (mishi_look.place_environment), this is for a project whose levels were built before them:

    python Tools/ue_remote.py Tools/make_sky_assets.py [--rebuild]
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mishi_look  # noqa: E402

importlib.reload(mishi_look)
made = mishi_look.ensure_sky_assets(rebuild="--rebuild" in sys.argv)
print("[MISHI] sky assets: %s" % ", ".join("%s %s" % (k, v.get_path_name() if v else None) for k, v in made.items()))
