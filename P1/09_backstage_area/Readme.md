# Encryption without Authentication

This exercise has a different structure than the other exercises, so we provide some additional information to help you understand the overall system.

There are two roles: **turnstile scanners** and **digital tickets**. A ticket represents a physical NFC pass with an ID and an embedded secret key. A scanner represents the gate device at the venue; it also has the same secret key and an ID. Both tickets and scanners keep lists of allowed IDs, representing peers they are willing to communicate with. You can find this information in the `configs/*.json` files.

**Scenario.** You have a powerful network sniffing device that can read all packets sent between a scanner and a ticket. However, your sniffer is installed at a **General Admission (GA)** turnstile, so you can only observe protocol executions between the GA scanner and GA tickets. Your goal is to successfully pass the **VIP/backstage gate**, using information obtained from a protocol execution at the GA turnstile.

You can interact with the scanner interfaces using the functionality in `backstage_area.py`. The main function of `backstage_area.py` shows how the overall system is set up and how your attack is executed. First, a transaction between a GA ticket and the GA scanner is executed and your sniffer records the network packets into `sniffed.json`. Your attack runs when calling `python3 backstage_area.py`, where you can use this sniffed information and also connect and send packets to the scanners. Finally, your goal is to **open the VIP/backstage gate** by interacting with the VIP scanner, without actually possessing a VIP ticket.

**Notes on tests.** On the test system, you will not have access to the secret key. You can only use the provided network interfaces to communicate with the scanners, as well as the transcript of the GA turnstile interaction in `sniffed.json`. For local testing, you can generate a new key file and the IDs of tickets and scanners using the provided `create_config.py`.
