// Step 4: the plan scored three ways on the same five requirements:
// the team's load test, the rehearsal and the month-end pilot.
import { workload } from "./data.js";
import { PILOT, REHEARSAL, pilot, play, rehearsal, show }
  from "./evaluate.js";
import { plan } from "./plan.js";

/** The team's load test: 300 close jobs from three accounts, no
 *  live questions, nothing fails. */
export const loadTest = () => workload().filter(j => j.lane === 1
  && ["t01", "t05", "t09"].includes(j.tenant)).slice(0, 300)
  .map((j, i) => ({ ...j, id: i + 1 }));

show("Load test", await play(plan, loadTest(), { crashes: [] }));
show("Rehearsal", await play(plan, rehearsal(), REHEARSAL));
show("Month-end pilot", await play(plan, pilot(), PILOT));
