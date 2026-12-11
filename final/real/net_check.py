r"""net_check.py - the check at the end of setup_net_vm.bat (VM only; reads and connects, changes nothing).

  1. a connection to 203.0.113.7:22 (documentation range, nobody owns it) must WAIT (time out), not fail at once with
     "unreachable network": that shows the default route on the loopback adapter works;
  2. while it waits, the TCP table must show it in state SYN_SENT (what run_loop.py --netwatch and net_helper.py read);
  3. no DNS (www.microsoft.com must not resolve) and no internet (8.8.8.8:53 must not answer).
Prints OK / FAIL per line; exit code 1 if anything failed.
"""
import os
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netwatch                                          # noqa: E402

fails = 0


def report(ok, text):
    global fails
    fails += 0 if ok else 1
    print("%s  %s" % ("OK  " if ok else "FAIL", text))


seen = []


def look():
    for _ in range(20):
        for row in netwatch.tcp_table():
            if row[2] == netwatch.TEST_ADDR and row[4] == "SYN_SENT":
                seen.append(row)
                return
        time.sleep(0.1)


t = threading.Thread(target=look)
t.start()
s = socket.socket()
s.settimeout(3)
t0 = time.time()
try:
    s.connect((netwatch.TEST_ADDR, 22))
    report(False, "a connection to %s:22 WORKED - the VM has a network!" % netwatch.TEST_ADDR)
except socket.timeout:
    report(True, "a connection to %s:22 waits (timed out after %.1f s): default route on the loopback adapter works"
           % (netwatch.TEST_ADDR, time.time() - t0))
except OSError as e:
    report(False, "a connection to %s:22 failed at once (%s): no default route on the loopback adapter" % (netwatch.TEST_ADDR, e))
finally:
    s.close()
t.join()
report(bool(seen), "the TCP table shows it as SYN_SENT %s" % (str(seen[0][:5]) if seen else ""))
try:
    ip = socket.gethostbyname("www.microsoft.com")
    report(False, "DNS works (www.microsoft.com = %s): the VM can reach a DNS server" % ip)
except OSError:
    report(True, "no DNS (www.microsoft.com does not resolve)")
try:
    socket.create_connection(("8.8.8.8", 53), timeout=3).close()
    report(False, "8.8.8.8:53 answered: the VM has internet!")
except OSError:
    report(True, "no internet (8.8.8.8:53 does not answer)")
sys.exit(1 if fails else 0)
