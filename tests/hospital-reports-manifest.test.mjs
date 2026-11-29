import assert from 'node:assert/strict';
import test from 'node:test';
import {validateHospitalReportsManifest} from '../publish-hospital-reports.mjs';

const observed = '2026-11-29T18:55:00.000Z';
const generated = '2026-11-29T19:00:00.000Z';
const clock = Date.parse(generated);
const general = {
  facilityId: 'h11',
  sourceUrl: 'https://www.korgialenio-benakio.gr/efimeries-2/',
  checkedAt: observed,
};
const elpisFailure = {
  facilityId: 'h10',
  sourceUrl: 'https://www.elpis.gr/politis/efimeries',
  status: 'source_unavailable',
  checkedAt: observed,
};

function sample() {
  const results = Array.from({length: 16}, (_, offset) => {
    const date = new Date(Date.UTC(2026, 10, 28 + offset)).toISOString().slice(0, 10);
    return {date, reports: [], checks: [elpisFailure], serverTime: generated};
  });
  results[3].checks = [{...general, status: 'reported'}, elpisFailure];
  results[3].reports = [{
    ...general,
    date: '2026-12-01',
    scope: 'general',
    start: '2026-12-01T12:30:00.000Z',
    end: '2026-12-02T06:00:00.000Z',
  }];
  return structuredClone({schemaVersion: 1, generatedAt: generated, timeZone: 'Europe/Athens', results});
}

test('a complete multi-day run can publish successes and technical failures together', () => {
  const manifest = sample();
  assert.deepEqual(validateHospitalReportsManifest(manifest, clock), manifest);
});

test('generation and source observation timestamps expire independently', () => {
  const manifest = sample();
  assert.throws(() => validateHospitalReportsManifest(manifest, clock + 31 * 60_000), /expired/);
  assert.throws(() => validateHospitalReportsManifest(manifest, clock - 60_000), /expired/);
  manifest.results[3].reports[0].checkedAt = '2026-11-29T18:20:00.000Z';
  assert.throws(() => validateHospitalReportsManifest(manifest, clock), /positive/);
});

test('origin mismatches and inconsistent positive checks are withheld', () => {
  const wrongOrigin = sample();
  wrongOrigin.results[3].reports[0].sourceUrl = 'https://lookalike.example/efimeries-2/';
  assert.throws(() => validateHospitalReportsManifest(wrongOrigin, clock), /positive/);
  const failed = sample();
  failed.results[3].checks[0].status = 'conflict';
  assert.throws(() => validateHospitalReportsManifest(failed, clock), /positive/);
  const missing = sample();
  missing.results[3].reports = [];
  assert.throws(() => validateHospitalReportsManifest(missing, clock), /Missing positive/);
});

test('the reported shift belongs to its Athens date and dates are contiguous', () => {
  const wrongDay = sample();
  wrongDay.results[3].reports[0].start = '2026-11-30T21:59:00.000Z';
  assert.throws(() => validateHospitalReportsManifest(wrongDay, clock), /hours/);
  const duplicate = sample();
  duplicate.results[1].date = duplicate.results[0].date;
  assert.throws(() => validateHospitalReportsManifest(duplicate, clock), /date/);
});
