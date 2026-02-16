# Structure
This directory contains everything you need for solving P2.
Each challenge is contained in its own directory and all challenges are self-contained.
This means that no challenge influences whether any other challenge can be solved by you.
There are 9 mandatory challenges and two bonus challenges.
There is no minimum requirement on how many challenges you need to solve as each challenge contributes points to your overall score according to the task description.
Make sure to read the task description thoroughly, especially the parts that are marked as important.


# InfoSec Docker Container
We provide you with a Docker file that contains tools and software needed for most of the hacklets.
Use this Docker container to test your implementation!
On our test system we use the same image for testing.
If your solution works locally but not in the Docker it is most likely not a valid solution!

While you can set up a development environment locally, **we only offer support for issues regarding the provided container.**

## Setup
Start by installing Docker on your system.
Note that you do not necessarily need to install a version that has GUI support.
After installing Docker and validating that your installation works, use the provided ```docker.sh``` script to build and run the provided container.
```docker.sh build``` will take care of building an image named ```infosec-2025-p2-student```.
## Testing
By invoking ```docker.sh test``` you will trigger the automated testing of all hacklets.
Take a look at ```tests.py``` to see how your exploits are tested.
We provide you with this testbench to facilitate local testing.
There are no private testcases running on the public testsystem.
Instead, we replace the hardcoded flag values found in ```flag.txt``` with randomized versions.

# Exploit Development
We provide you with an exploit template for each hacklet task (```template.py```).
This template already supports helpful features like printing debug output for all communications between the ELF and the exploit script or starting with a GDB instance attached to the ELF.
Make sure to **implement your exploit between the two student code markers and avoid deleting or otherwise modifying the markers**.

During development, it is handy to use ```docker.sh interactive``` to spawn an interactive version of the container.
The ```mnt/host``` directory is set up to mount the directory of your host file system.
Thus, any change that you make in this directory is permanent and all modifications done outside the container are immediately visible in the container.
The ```/tmp/app``` directory mirrors your host directory at the moment of invoking the docker script.
Any changes done in ```/tmp/app``` are temporary and will not be seen on the host.
However, the docker script automatically sets the permissions in ```/tmp/app``` to equal the permissions on the test system.
Thus, you can use ```/tmp/app``` for testing whether your exploits actually work by starting them as the ```student``` user.


When developing your exploit, you may want to use GDB while sending your payload to the victim ELF.
For that, start ```tmux``` (pre-installed in the container) and use ```python ./exploit.py GDB```.
This should spawn a second pane showing the output of GDB.
Note that you must start tmux first for the GDB mode to work.

You can enable debug output by calling your exploit as ```python ./exploit.py DEBUG```.
This will print all communication between your exploit script and the executable you are attacking.

# Restoring the original executables
The ```upstream_code.zip``` archive contains the original ELF files that are used for testing.
If you want to restore any of the ELF files just copy the corresponding file from the archive over the current file version.
The group-specific files are found in the ```challenges``` branch in your student repository.

