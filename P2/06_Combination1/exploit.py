#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# This exploit template was generated via:
# $ pwn template ./main.elf
from pwn import *
import re

# Set up pwntools for the correct architecture
exe = context.binary = ELF(args.EXE or './main.elf')
# This is necessary to spawn the debugger in a separate panel
# Make sure to start tmux before using the GDB argument, else you will get some error
context(terminal=['tmux', 'split-window', '-h'])
# Regex used to find the flag in the output of the program
flag_regex = re.compile("(InfoSec{.+[^}]})")

# Many built-in settings can be controlled on the command-line and show up
# in "args".  For example, to dump all data sent/received, and disable ASLR
# for all created processes...
# ./exploit.py DEBUG NOASLR


def start(argv=[], *a, **kw):
    '''Start the exploit against the target.'''
    if args.GDB:
        return gdb.debug([exe.path] + argv, gdbscript=gdbscript, *a, **kw)
    else:
        return process([exe.path] + argv, *a, **kw)

# Specify your GDB script here for debugging
# GDB will be launched if the exploit is run via e.g.
# ./exploit.py GDB
gdbscript = '''
tbreak main
continue
'''.format(**locals())

io = start()
# Student Code Area.
# Add whatever you need in this area
########################################################################
# begin student code


# end student code
########################################################################

io.interactive()

