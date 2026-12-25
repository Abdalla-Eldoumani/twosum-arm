# two-sum

The two-sum problem asks which two numbers in a list add up to a target. This program, written in ARM64 assembly, solves it twice on the same list, first by trying every pair and then with a hash table, and draws each comparison in your terminal as it makes it.

You can [run it in a browser](https://aarch64-playground.com/playground?example=two-sum) with nothing to install.

![The hash table on the collision preset, with a number walking past full slots until it finds a free one](docs/collision.gif)

That's the collision preset, the one that's the most fun to watch. 0, 16, 32 and 48 all want slot 0 of the table, so by the time 48 goes in it has to try slots 0, 1, 2 and 3.

## Why

I was scrolling reels one night, someone was solving two-sum in
Python, and the top comment was "now do it in assembly." So here
it is. That's it. No deeper story. This is nothing short of a toy "project".

## Getting started

On Linux:

    sudo apt install make m4 gcc-aarch64-linux-gnu qemu-user
    git clone https://github.com/Abdalla-Eldoumani/twosum-arm
    cd twosum-arm
    make run

On Windows, do the same inside WSL. On a Mac, use any Linux arm64 VM.

The Makefile cross-compiles on a PC and starts the program with `qemu-aarch64`. On an ARM machine it uses the normal compiler and no emulator, and the first line is only `sudo apt install make m4 gcc`.

Press Enter, then 1 and 6 for the collision preset and 7 to watch both solvers. There are five more presets, or you can type in a list of your own. It needs a window of 80x24.

## Console mode

`./two_sum_viz console` asks the same questions one line at a time and just prints the answers. On a PC it goes through the emulator:

    $ qemu-aarch64 ./two_sum_viz console
    two-sum -- brute force O(n^2) and hash set O(n)
    type an array and a target; each solver prints the pair it finds.
    how many elements (1 to 10): 4
    arr[0] = 2
    arr[1] = 7
    arr[2] = 11
    arr[3] = 15
    target sum (-9999 to 9999): 9
    brute force:  arr[0] (2) + arr[1] (7) = 9   comparisons: 1
    hash set:     arr[0] (2) + arr[1] (7) = 9   probes: 3
    brute force checks every pair; the hash set trades a table for the loop.

`make test` types 300 random lists into it and compares what both solvers say with plain Python. Then it plays the six presets on screen and checks that the drawing ends on the same answers.

## Small print

A list stops at 10 numbers from -99 to 999, because that's what fits across the screen. If more than one pair adds up, the two solvers can name different ones. Trying every pair finds the first in reading order, and the hash table stops at the first number whose partner it has already seen.

The frame and the colours come from [dsav](https://github.com/Abdalla-Eldoumani/dsav), a bigger visualizer I made.

## License

MIT. Go crazy.
