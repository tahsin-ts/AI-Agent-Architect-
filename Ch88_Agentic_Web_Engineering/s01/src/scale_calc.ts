// Step 8 · Sign-ups, rows, agent spend and review time at 1x, 3x, 10x.
const A = { signupsPerDay: 1912 / 19, peakFactor: 50, postUs: 60,
            featuresPerQuarter: 300, callsPerFeature: 24,
            tokensPerCall: 9000, usdPerMTok: 6, retentionDays: 365,
            reviewHours: 0.5 };                                // [A]
console.log("inputs [A]:", JSON.stringify(A));
for (const x of [1, 3, 10]) {
  const day = A.signupsPerDay * x;
  const peakPerSec = day / 86400 * A.peakFactor;
  const cpu = peakPerSec * A.postUs / 1e6;
  const rows = day * A.retentionDays;
  const feats = A.featuresPerQuarter * x / 3;              // a month
  const spend = feats * A.callsPerFeature * A.tokensPerCall / 1e6 *
    A.usdPerMTok;
  console.log(`${x}x: ${day.toFixed(0)} sign-ups/day, peak ` +
    `${peakPerSec.toFixed(2)}/s, handler CPU ${(cpu * 100).toFixed(4)}%` +
    `, rows/year ${rows.toFixed(0)}, features/month ${feats}, ` +
    "agent spend " + "$" + `${spend.toFixed(0)}/month, review ` +
    `${(feats * A.reviewHours).toFixed(0)} h/month`);
}
