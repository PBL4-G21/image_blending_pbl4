"""!
@file main.py
@brief Entry point of the two-projector blending program.

Commands: prepare, pattern, tune and show. See README.md for how to run them in
the room.

The classes are in the pbl4_g2 package, generated with M+ from the UML class
diagrams (repository uml_diagrams). This file is written by hand: it holds the
module-level functions (the main_py module box in the class diagram).
"""
import argparse
import sys

from pbl4_g2.blending_app import BlendingApp

## Default source picture.
ORIGINAL = "images/original/panorama_lake.jpg"


def build_parser():
    """!
    @brief Build the command-line parser.

    @return argparse.ArgumentParser with the commands prepare, pattern, tune and show.
    """
    parser = argparse.ArgumentParser(description="PBL4 two-projector blending")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--out", default="images",
                        help="folder for generated images (default: images)")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_side(p):
        """!
        @brief Add the --side and --offset-x options to a command.

        @param[in] p Sub-parser of the command.
        """
        p.add_argument("--side", required=True, choices=["left", "right"])
        p.add_argument("--offset-x", type=int, default=0,
                       help="x of the projector display, e.g. 1470 for an extended screen")

    p = sub.add_parser("prepare", help="build masks and blended images")
    p.add_argument("--image", default=ORIGINAL)
    p.add_argument("--overlap-px", type=int, default=0,
                   help="measured overlap in pixels (overrides config.json)")
    p.add_argument("--geometry", action="store_true",
                   help="ignore measured overlap and use the geometry model")

    pt = sub.add_parser("pattern", help="show a ruler pattern to measure the overlap")
    add_side(pt)
    pt.add_argument("--save", help="write the pattern to this file instead of showing it")

    t = sub.add_parser("tune", help="manual keys for overlap and gamma")
    add_side(t)
    t.add_argument("--image", default=ORIGINAL)

    s = sub.add_parser("show", help="show one side full screen")
    add_side(s)
    s.add_argument("--what", choices=["original", "blended", "pattern"], default="blended",
                   help="original = without blending (shows the bright band), blended = final")
    s.add_argument("--image", help="show this image file instead")
    return parser


def main(argv=None):
    """!
    @brief Parse the command line and run the command.

    @param[in] argv Command-line arguments; None uses sys.argv.
    @return Exit code of the command.
    """
    a = build_parser().parse_args(argv)
    app = BlendingApp(a.config, a.out)
    if a.command == "prepare":
        return app.prepare(a.image, a.overlap_px, a.geometry)
    if a.command == "pattern":
        return app.pattern(a.side, a.offset_x, a.save)
    if a.command == "tune":
        return app.tune(a.side, a.image, a.offset_x)
    if a.command == "show":
        return app.show(a.side, a.offset_x, a.what, a.image)


if __name__ == "__main__":
    sys.exit(main())
