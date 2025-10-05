#!/usr/bin/env python3

from kipy import KiCad
from kipy.board import Board
import argparse
import os,sys

# artwork.pretty is intended to be used as a private git submodule.
# People pulling your open-source hardware project won't be able to
# load in the footprints from that library, but they will still be
# able to engage with the rest of the document.

kc = KiCad()
board = kc.get_board()
project_name = os.path.splitext(board.document.board_filename)[0]
project_path = board.document.project.path

output_dir = './'
config_file = os.path.join(project_path, project_name+'.artwork-path')
if os.path.isfile(config_file):
    with open(config_file, "r") as configfile:
        output_dir = configfile.readline().rstrip()

if not os.path.isabs(output_dir):
    output_dir = os.path.normpath(os.path.join(project_path, output_dir))

library_name = f"{project_name}.pretty"
library_path = os.path.join(output_dir, library_name)

print(f"Project name: {project_name}")
print(f"Config file: {config_file}")
print(f"Output dir: {output_dir}")
print(f"Library path: {library_path}")
os.makedirs(library_path, exist_ok=True)

def is_artwork(f):
    return f.reference_field.text.value[0] == 'G'

def get_art():
    return(list(filter(is_artwork, board.get_footprints())))

def annotate(footprints):
    c = board.begin_commit()
    rds = set()
    to_annotate = set()
    
    for fp in footprints:
        try:
            rd = int(fp.reference_field.text.value[1:])
            rds.add(rd)
        except:
            to_annotate.add(fp)

    for fp in to_annotate:
        i = 0
        while (i in rds):
            i += 1
        fp.reference_field.text.value = f"G{i}"
        fp.value_field.text.value = f"{fp.value_field.text.value}{i}"
        fp.definition.id.library = "artwork"
        fp.definition.id.name = fp.value_field.text.value
        board.update_items(fp)
        rds.add(i)
    board.push_commit(c)

def main():
    art = get_art()

    if (len(art) != 0):

        annotate(art)

        c = board.begin_commit()

        shapes = []
        for fp in art:
            # If footprint has no graphic shapes, assume it has already been slurped
            # don't overwrite the kicad_mod file with an empty one
            if len(fp.definition.shapes) < 1:
                continue
            board.clear_selection()
            board.add_to_selection(fp)
            fp_name = fp.value_field.text.value
            fpt = board.get_selection_as_string()
            fout = os.path.join(library_path, f"{fp_name}.kicad_mod")
            with open (fout, "w") as file:
                file.write(fpt)
            print(f"Saved to {fout}.")
            for shape in fp.definition.shapes:
                shapes.append(shape)
            board.update_items(fp)

        board.push_commit(c)

        c = board.begin_commit()
        board.remove_items(shapes)
        board.push_commit(c)

if __name__ == '__main__':
    old_selection = board.get_selection()
    board.clear_selection()
    main()
    board.clear_selection()
    board.add_to_selection(old_selection)
