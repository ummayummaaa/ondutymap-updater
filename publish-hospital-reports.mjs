import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const REPOSITORY = 'repos/ummayummaaa/ondutymap-updater/';
const PATH = 'contents/hospital-reports.json';
const MAX_AGE = 30 * 60_000;
const DAY = 24 * 60 * 60_000;
const origins = new Map([
  ['h10', 'https://www.elpis.gr'],
  ['dromokaiteio', 'https://dromokaiteio.gov.gr'],
  ['h5', 'https://paidon-agiasofia.gr'],
  ['h14', 'https://www.pammakaristos-hosp.gr'],
  ['h11', 'https://www.korgialenio-benakio.gr'],
  ['h23', 'https://www.paidon-pentelis.gr'],
  ['thriasio', 'https://thriassio-hosp.gr'],
  ['h0', 'https://evaggelismos-hosp.gr'],
]);
const statuses = new Set(['reported', 'no_dated_publication', 'conflict', 'source_unavailable']);
const athensDay = new Intl.DateTimeFormat('en-CA', {timeZone: 'Europe/Athens', year: 'numeric', month: '2-digit', day: '2-digit'});

function timestamp(value) {
  const ms = typeof value === 'string' ? Date.parse(value) : NaN;
  return Number.isFinite(ms) && new Date(ms).toISOString() === value ? ms : NaN;
}

function dayNumber(value) {
  return typeof value === 'string' && /^20\d{2}-\d{2}-\d{2}$/.test(value)
    ? timestamp(value + 'T00:00:00.000Z') / DAY : NaN;
}

function allowedSource(facilityId, value) {
  if (typeof value !== 'string' || value.length > 1000 || !origins.has(facilityId)) return false;
  try {
    const url = new URL(value);
    return url.origin === origins.get(facilityId) && !url.username && !url.password && !url.search && !url.hash;
  } catch {
    return false;
  }
}

export function validateHospitalReportsManifest(manifest, now = Date.now()) {
  const generated = timestamp(manifest?.generatedAt);
  if (manifest?.schemaVersion !== 1 || manifest.timeZone !== 'Europe/Athens' || !Number.isFinite(generated) ||
      generated < now - MAX_AGE || generated > now + 30_000 || !Array.isArray(manifest.results) ||
      manifest.results.length !== 16) throw Error('Invalid or expired hospital reports manifest');
  const today = dayNumber(athensDay.format(generated));
  const first = dayNumber(manifest.results[0]?.date);
  if (first < today - 2 || first > today - 1 || !Number.isFinite(first)) throw Error('Invalid hospital reports horizon');
  for (const [index, result] of manifest.results.entries()) {
    const response = timestamp(result?.serverTime);
    if (dayNumber(result?.date) !== first + index || !Number.isFinite(response) ||
        response < generated - MAX_AGE || response > generated ||
        !Array.isArray(result.checks) || !result.checks.length || result.checks.length > origins.size ||
        !Array.isArray(result.reports) || result.reports.length > result.checks.length) {
      throw Error('Invalid hospital report date or observed time');
    }
    const checkByFacility = new Map();
    for (const check of result.checks) {
      if (!allowedSource(check?.facilityId, check?.sourceUrl) || !statuses.has(check.status) ||
          checkByFacility.has(check.facilityId) || !(timestamp(check.checkedAt) >= generated - MAX_AGE) ||
          timestamp(check.checkedAt) > response) throw Error('Invalid source check');
      checkByFacility.set(check.facilityId, check);
    }
    for (const report of result.reports) {
      const check = checkByFacility.get(report?.facilityId);
      const observed = timestamp(report?.checkedAt);
      if (report?.date !== result.date || check?.status !== 'reported' || !allowedSource(report.facilityId, report.sourceUrl) ||
          !['general', 'limited'].includes(report.scope) || !(observed >= generated - MAX_AGE) ||
          observed > timestamp(check.checkedAt) || (report.basis !== undefined && report.basis !== 'annual_plan')) {
        throw Error('Invalid positive hospital report');
      }
      if (report.start !== undefined || report.end !== undefined) {
        const start = timestamp(report.start);
        const end = timestamp(report.end);
        if (!Number.isFinite(start) || !(end > start) || end - start > 26 * 60 * 60_000 ||
            athensDay.format(start) !== report.date || report.basis === 'annual_plan') throw Error('Invalid report hours');
      }
      checkByFacility.delete(report.facilityId);
    }
    if ([...checkByFacility.values()].some(check => check.status === 'reported')) throw Error('Missing positive report');
  }
  if (timestamp(manifest.results.at(-1).serverTime) !== generated) throw Error('Manifest observation time mismatch');
  return manifest;
}

function repositoryApi(path, {method, body, missing = false} = {}) {
  const args = ['api', REPOSITORY + path];
  if (method) args.push('--method', method);
  if (body) args.push('--input', '-');
  try {
    return JSON.parse(execFileSync('gh', args, {
      stdio: ['pipe', 'pipe', 'pipe'],
      encoding: 'utf8',
      input: body ? JSON.stringify(body) : undefined,
      timeout: 30_000,
    }));
  } catch (error) {
    if (missing && String(error.stderr).includes('HTTP 404')) return null;
    throw Error('Hospital reports repository operation failed');
  }
}

function publish(filename) {
  const raw = readFileSync(filename);
  if (raw.length > 150_000) throw Error('Hospital reports manifest exceeds size limit');
  const manifest = validateHospitalReportsManifest(JSON.parse(raw));
  const existing = repositoryApi(PATH + '?ref=source-mirror', {missing: true});
  const body = {
    message: 'Publish hospital website observations',
    branch: 'source-mirror',
    content: raw.toString('base64'),
  };
  if (existing) {
    const prior = JSON.parse(Buffer.from(existing.content, 'base64'));
    if (!Number.isFinite(timestamp(prior.generatedAt)) || prior.generatedAt >= manifest.generatedAt) {
      throw Error('Refusing hospital report timestamp regression');
    }
    body.sha = existing.sha;
  }
  const result = repositoryApi(PATH, {method: 'PUT', body});
  const results = manifest.results;
  console.log(JSON.stringify({
    generatedAt: manifest.generatedAt,
    commit: result.commit.sha,
    dates: results.map(day => day.date),
    positiveReports: results.reduce((total, day) => total + day.reports.length, 0),
    sourceIssues: results.flatMap(day => day.checks
      .filter(check => ['source_unavailable', 'conflict'].includes(check.status))
      .map(({facilityId, status}) => ({date: day.date, facilityId, status}))),
  }));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  publish(process.argv[2]);
}
