# Step 5.7, alternative: no migration. Close each paused release-1
# run and start it again from its request on release 2.
from minigraph import END

def restart(saver, thread, runner_v2, mail):
    cp = saver.latest(thread)
    if cp["status"] != "interrupted":
        return "skip"                     # only paused runs
    saver.put(thread, cp["step"] + 1, cp["graph"], END, cp["state"],
              "done")                     # close the old run
    mail.send(cp["state"]["requester"],
              f"{thread} restarted on the new process")
    new = thread + "-r2"                  # a fresh thread id
    inputs = {k: cp["state"][k]
              for k in ("request", "team", "requester")}
    return runner_v2.run(new, inputs)["status"]
