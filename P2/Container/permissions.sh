#!/bin/bash
# This script sets the permissions for the hacklets directories such that
# - the testsystem user owns all flag files and executable files
# - the SUID bit of all main.elf files is set
# - the student user only has permissions to execute main.elf and write to solution.txt
# - in some cases grant the student user file creation privileges

# DO NOT RUN THIS SCRIPT ON YOUR HOST MACHINE



declare -A COLOR=(
  ["BLACK"]='\033[0;30m'
  ["DARK_GRAY"]='\033[1;30m'
  ["RED"]='\033[0;31m'
  ["LIGHT_RED"]='\033[1;31m'
  ["GREEN"]='\033[0;32m'
  ["LIGHT_GREEN"]='\033[1;32m'
  ["BROWN_ORANGE"]='\033[0;33m'
  ["YELLOW"]='\033[1;33m'
  ["BLUE"]='\033[0;34m'
  ["LIGHT_BLUE"]='\033[1;34m'
  ["PURPLE"]='\033[0;35m'
  ["LIGHT_PURPLE"]='\033[1;35m'
  ["CYAN"]='\033[0;36m'
  ["LIGHT_CYAN"]='\033[1;36m'
  ["LIGHT_GRAY"]='\033[0;37m'
  ["WHITE"]='\033[1;37m'
)
NO_COLOR='\033[0m'


function debug {
  COL=${COLOR[$1]}
  if [[ ! -z "$COL" ]]; then
    printf "${COL}$2${NO_COLOR}\n"
  else
    printf "$2\n"
  fi
}

function debug_info {
  debug $1 "[INFO] $2"
}

function debug_fail {
  debug "RED" "[FAIL] $1"
}


# Check if the script is run as root, abort!
if [[ $EUID -eq 0 ]]; then
  debug_fail "There is NO situation in which you need to run this script as the root user!\nStop messing up your system."
  exit 1
fi

# Check if we are the testsystem user
USER_NAME=$(whoami)
if [[ "$USER_NAME" != "testsystem" ]]; then
  debug_fail "This script must be run as user 'testsystem' (current: $USER_NAME)."
  exit 1
fi

# Check if we are in the correct directory
CUR_DIR=$(pwd)
if [[ "$CUR_DIR" != "/tmp/app" ]]; then
  debug_fail "This script must be run in /tmp/app and not in $CUR_DIR"
  exit 1
fi

# Should be in a somewhat sane state here
# Ensure that the student user cannot create arbitrary files in
# the hacklet directories. Set sticky bit to avoid file deletion
find . -name "*\_*" -type d -exec chmod 1755 {} +
find . -type d -name "[0-9]*" -exec touch {}/solution.txt \;
# Then, change permissions for all main.elf files
# This sets the SUID bit and ensures that the student user can 
# execute main.elf
chmod 2575 */main.elf
# Set flag to be only readable by the testsystem user
chmod 440 */flag.txt
# Set solution.txt to be writable by the student user
chmod 666 */solution.txt

# Some hacklets require file creation permissions for the user
chmod 1777 ./05_Race
chmod 1777 ./07_RE1
