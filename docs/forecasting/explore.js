const horizons = [[700.794,1988.391,64.756],[789.297,1967.59,59.885],[857.76,2001.4,57.142],[1089.02,2174.681,49.923],[1546.568,2676.447,42.216],[1674.609,2896.8,42.191],[1710.528,2898.569,40.987],[1708.132,2892.916,40.955],[1781.216,2929.014,39.187],[1964.837,3105.499,36.73],[2154.131,3195.574,32.59],[2255.939,3321.976,32.09],[2302.417,3365.276,31.583],[2248.657,3228.961,30.36],[2138.503,3055.788,30.018],[1970.193,2893.895,31.919],[1764.403,2660.89,33.691],[1672.999,2531.054,33.901],[1569.257,2430.122,35.425],[1583.662,2327.28,31.952],[1487.03,2167.336,31.389],[1481.768,2121.35,30.15],[1364.554,2030.734,32.805],[1282.568,1981.576,35.275]];
const scenarios = [{"scenario":"historical control","simulated":false,"from_utc":"2025-02-10T00:00:00+00:00","to_utc_exclusive":"2025-02-17T00:00:00+00:00","missing_or_invalid":0,"duplicate_rows":0,"unexpected_timestamps":0,"late_reports":null,"feed_alert":false,"model_alert":false,"candidate_mae_mwh":1271.388,"baseline_mae_mwh":1564.508,"mae_ratio":0.8126,"model_status":"evaluated"},{"scenario":"candidate forecast +10,000 MWh","simulated":true,"from_utc":"2025-02-10T00:00:00+00:00","to_utc_exclusive":"2025-02-17T00:00:00+00:00","missing_or_invalid":0,"duplicate_rows":0,"unexpected_timestamps":0,"late_reports":null,"feed_alert":false,"model_alert":true,"candidate_mae_mwh":9320.193,"baseline_mae_mwh":1564.508,"mae_ratio":5.9573,"model_status":"evaluated"},{"scenario":"three missing actuals","simulated":true,"from_utc":"2025-02-10T00:00:00+00:00","to_utc_exclusive":"2025-02-17T00:00:00+00:00","missing_or_invalid":3,"duplicate_rows":0,"unexpected_timestamps":0,"late_reports":null,"feed_alert":true,"model_alert":null,"candidate_mae_mwh":null,"baseline_mae_mwh":null,"mae_ratio":null,"model_status":"suppressed: resolve feed alert first"},{"scenario":"late delivery metadata","simulated":true,"from_utc":"2025-02-10T00:00:00+00:00","to_utc_exclusive":"2025-02-17T00:00:00+00:00","missing_or_invalid":0,"duplicate_rows":0,"unexpected_timestamps":0,"late_reports":1,"feed_alert":true,"model_alert":null,"candidate_mae_mwh":null,"baseline_mae_mwh":null,"mae_ratio":null,"model_status":"suppressed: resolve feed alert first"}];
const number = new Intl.NumberFormat('en', { maximumFractionDigits: 1 });
const el = (id) => document.getElementById(id);
const horizon = el('horizon');
for (const [index] of horizons.entries()) horizon.add(new Option('Hour ' + (index + 1), String(index)));
function displayHorizon() {
  const [candidate, baseline, reduction] = horizons[Number(horizon.value)];
  el('candidate-mae').textContent = number.format(candidate) + ' MWh';
  el('baseline-mae').textContent = number.format(baseline) + ' MWh';
  el('relative-mae').textContent = reduction === 0 ? 'No change' : number.format(Math.abs(reduction)) + '% ' + (reduction > 0 ? 'lower' : 'higher');
}
horizon.addEventListener('change', displayHorizon);
displayHorizon();
el('explorer').hidden = false;

const labels = ['Historical control', 'Simulated forecast error', 'Simulated missing observations', 'Simulated late delivery'];
const actions = [
  'Feed and model clear. Continue observing.',
  'Feed clear, model alert. Compare candidate and baseline residuals before deciding whether to fall back.',
  'Feed alert: three actuals missing. Restore source coverage before scoring model error.',
  'Feed alert: one late report in the simulated arrival metadata. Confirm timing and replay scoring.'
];
const scenario = el('scenario');
for (const [index, label] of labels.entries()) scenario.add(new Option(label, String(index)));
function displayScenario() {
  const index = Number(scenario.value);
  const recent = scenarios[index];
  const metric = recent.candidate_mae_mwh === null ? ' Candidate MAE not scored.' :
    ' Candidate MAE: ' + number.format(recent.candidate_mae_mwh) + ' MWh.';
  el('scenario-result').textContent = actions[index] + metric;
}
scenario.addEventListener('change', displayScenario);
displayScenario();
el('scenario-explorer').hidden = false;
