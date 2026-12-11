import { expect, Page, test } from "@playwright/test";

const MOCK_API_BASE = "http://127.0.0.1:8000";
const PATIENT_ID = "11111111-1111-4111-8111-111111111111";
const ENCOUNTER_ID = "22222222-2222-4222-8222-222222222222";
const REPLAY_ID = "33333333-3333-4333-8333-333333333333";
const COMPARISON_ID = "55555555-5555-4555-8555-555555555555";

async function signInToApi(page: Page) {
  await page.getByRole("button", { name: /Sign in to API/i }).click();
  await page.locator("#session-tenant").fill("tenant-replay");
  await page.locator("#session-token").fill("token-replay");
  await page.getByRole("button", { name: /Use for this session/i }).click();
  await expect(page.getByRole("button", { name: /Sign out · tenant tenant-replay/i })).toBeVisible();
}

async function navigateToPatients(page: Page) {
  const width = page.viewportSize()?.width ?? 1440;
  if (width <= 820) {
    const openNav = page.getByRole("button", { name: "Open navigation" });
    await openNav.waitFor({ state: "visible" });
    await openNav.focus();
    await page.keyboard.press("Enter");
    await page.locator("aside.sidebar.sidebar-open").waitFor({ state: "visible" });
  }
  await page.locator("aside.sidebar").getByRole("link", { name: "Patients", exact: true }).click();
}

function buildPatientContext() {
  return {
    patient_id: PATIENT_ID,
    source_system: "synthetic-replay-fixture",
    synthetic: true,
    resource_data: { resourceType: "Patient", id: PATIENT_ID },
    provenance: {
      source_system: "synthetic-replay-fixture",
      source_record_id: "source-patient-1",
      source_resource_type: "Patient",
      source_record_id_external: "external-patient-1",
      source_version_id: "v1",
      source_last_updated_at: "2026-12-01T08:00:00Z",
      source_recorded_at: "2026-12-01T08:00:00Z",
      effective_time: "2026-12-01T08:00:00Z",
      received_at: "2026-12-01T08:00:01Z",
      payload_sha256: "a".repeat(64),
      transform_version: "m12-test",
      import_batch_id: "batch-replay-1"
    },
    data_quality: []
  };
}

function buildReplay() {
  const patient = buildPatientContext();
  const timeline = [
    {
      resource_type: "Encounter",
      resource_id: ENCOUNTER_ID,
      encounter_id: ENCOUNTER_ID,
      relationship_scope: "encounter",
      effective_time: "2026-12-01T09:00:00Z",
      source_record_id: "source-encounter-1",
      provenance: {
        source_system: "synthetic-replay-fixture",
        source_record_id: "source-encounter-1",
        source_resource_type: "Encounter",
        source_record_id_external: "external-encounter-1",
        source_version_id: "v1",
        source_last_updated_at: "2026-12-01T09:00:00Z",
        source_recorded_at: "2026-12-01T09:00:00Z",
        effective_time: "2026-12-01T09:00:00Z",
        received_at: "2026-12-01T09:00:01Z",
        payload_sha256: "b".repeat(64),
        transform_version: "m12-test",
        import_batch_id: "batch-replay-1"
      },
      resource_data: { resourceType: "Encounter", id: ENCOUNTER_ID, status: "finished" }
    },
    {
      resource_type: "Observation",
      resource_id: "44444444-4444-4444-8444-444444444444",
      encounter_id: ENCOUNTER_ID,
      relationship_scope: "encounter",
      effective_time: "2026-12-01T09:10:00Z",
      source_record_id: "source-observation-1",
      provenance: {
        source_system: "synthetic-replay-fixture",
        source_record_id: "source-observation-1",
        source_resource_type: "Observation",
        source_record_id_external: "external-observation-1",
        source_version_id: "v1",
        source_last_updated_at: "2026-12-01T09:10:00Z",
        source_recorded_at: "2026-12-01T09:10:00Z",
        effective_time: "2026-12-01T09:10:00Z",
        received_at: "2026-12-01T09:10:01Z",
        payload_sha256: "c".repeat(64),
        transform_version: "m12-test",
        import_batch_id: "batch-replay-1"
      },
      resource_data: {
        resourceType: "Observation",
        id: "external-observation-1",
        valueQuantity: { value: 42, unit: "synthetic-unit" }
      }
    }
  ];
  const snapshot = {
    schema_version: "northstar.synthetic-patient-context-replay.v1",
    scope: "synthetic_nonclinical_encounter_context_replay",
    synthetic_only: true,
    patient_id: PATIENT_ID,
    encounter_id: ENCOUNTER_ID,
    patient,
    timeline,
    resource_counts: { Encounter: 1, Observation: 1 },
    quality_flag_count: 0,
    clinical_input_mapping: {
      status: "not_approved",
      version: null,
      clinical_draft_generation_enabled: false,
      reason_code: "clinician_input_mapping_not_approved"
    },
    clinical_draft_generation_enabled: false,
    interpretation: "none_context_capture_only"
  };
  const createdAt = "2026-12-11T15:00:00Z";
  const snapshotSha256 = "d".repeat(64);
  const sourceRecordManifest = timeline.map((item) => ({
    resource_type: item.resource_type,
    resource_id: item.resource_id,
    relationship_scope: item.relationship_scope,
    encounter_id: item.encounter_id,
    effective_time: item.effective_time,
    source_record_id: item.source_record_id,
    source_system: item.provenance?.source_system ?? null,
    source_record_id_external: item.provenance?.source_record_id_external ?? null,
    source_version_id: item.provenance?.source_version_id ?? null,
    source_payload_sha256: item.provenance?.payload_sha256 ?? null,
    source_last_updated_at: item.provenance?.source_last_updated_at ?? null,
    source_recorded_at: item.provenance?.source_recorded_at ?? null,
    received_at: item.provenance?.received_at ?? null,
    transform_version: item.provenance?.transform_version ?? null,
    import_batch_id: item.provenance?.import_batch_id ?? null
  }));
  return {
    replay_id: REPLAY_ID,
    patient_id: PATIENT_ID,
    encounter_id: ENCOUNTER_ID,
    created_at: createdAt,
    snapshot_version: "northstar.synthetic-patient-context-replay.v1",
    snapshot_sha256: snapshotSha256,
    resource_count: timeline.length,
    scope: "synthetic_nonclinical_encounter_context_replay",
    integrity_status: "verified",
    clinical_draft_generation_enabled: false,
    decision_replay_envelope_version: "northstar.synthetic-patient-decision-replay-envelope.v1",
    decision_replay_envelope_sha256: "e".repeat(64),
    source_record_count: sourceRecordManifest.length,
    data_quality_flag_count: patient.data_quality.length,
    decision_run_link_status: "not_linked",
    decision_replay_envelope: {
      schema_version: "northstar.synthetic-patient-decision-replay-envelope.v1",
      scope: "synthetic_nonclinical_decision_replay_envelope",
      synthetic_only: true,
      replay_id: REPLAY_ID,
      patient_id: PATIENT_ID,
      encounter_id: ENCOUNTER_ID,
      captured_at: createdAt,
      context_snapshot_version: "northstar.synthetic-patient-context-replay.v1",
      context_snapshot_sha256: snapshotSha256,
      context_integrity_status: "verified",
      source_record_count: sourceRecordManifest.length,
      source_record_manifest: sourceRecordManifest,
      data_quality_flag_count: patient.data_quality.length,
      data_quality_flags: patient.data_quality,
      clinical_input_mapping: snapshot.clinical_input_mapping,
      clinical_draft_generation_enabled: false,
      decision_run_link: {
        status: "not_linked",
        decision_run_id: null,
        reason_code: "patient_specific_decision_execution_not_enabled"
      },
      interpretation: "none_context_provenance_only",
      envelope_sha256: "e".repeat(64)
    },
    snapshot
  };
}

test.describe("M12 synthetic encounter context replay", () => {
  test("captures, lists and reopens the immutable encounter snapshot", async ({ page }) => {
    let createCount = 0;
    let reopenCount = 0;
    const replay = buildReplay();
    let savedComparisonPayload: Record<string, unknown> | null = null;

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(MOCK_API_BASE + "/**", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      const path = url.pathname;

      if (path === "/health/live" || path === "/health/ready") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ status: "ok" })
        });
        return;
      }

      if (path === "/api/v1/ai/status") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            enabled: false,
            available: false,
            provider: "ollama",
            model_configured: false,
            reason_code: "disabled_or_non_development_environment"
          })
        });
        return;
      }

      if (path === "/api/v1/patient-context/patients" && request.method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            synthetic_only: true,
            items: [{
              patient_id: PATIENT_ID,
              source_system: "synthetic-replay-fixture",
              source_patient_id: "external-patient-1",
              updated_at: "2026-12-01T08:00:00Z",
              synthetic: true
            }]
          })
        });
        return;
      }

      if (path === "/api/v1/patient-context/patients/" + PATIENT_ID + "/decision-context") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            patient_id: PATIENT_ID,
            encounter_id: null,
            synthetic: true,
            snapshot_sha256: "e".repeat(64),
            patient: buildPatientContext(),
            timeline: replay.snapshot.timeline,
            resource_counts: { Encounter: 1, Observation: 1 },
            quality_flag_count: 0,
            clinical_input_mapping: {
              status: "not_approved",
              version: null,
              clinical_draft_generation_enabled: false,
              reason_code: "clinician_input_mapping_not_approved"
            },
            scope: "synthetic_nonclinical_context_preview"
          })
        });
        return;
      }

      const replayCollection = "/api/v1/patient-context/patients/" + PATIENT_ID + "/decision-replays";
      if (path === replayCollection && request.method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            synthetic_only: true,
            items: createCount === 0 ? [] : [{
              replay_id: replay.replay_id,
              patient_id: replay.patient_id,
              encounter_id: replay.encounter_id,
              created_at: replay.created_at,
              snapshot_version: replay.snapshot_version,
              snapshot_sha256: replay.snapshot_sha256,
              resource_count: replay.resource_count,
              scope: replay.scope,
              integrity_status: replay.integrity_status,
              clinical_draft_generation_enabled: false,
              decision_replay_envelope_version: replay.decision_replay_envelope_version,
              decision_replay_envelope_sha256: replay.decision_replay_envelope_sha256,
              source_record_count: replay.source_record_count,
              data_quality_flag_count: replay.data_quality_flag_count,
              decision_run_link_status: replay.decision_run_link_status
            }]
          })
        });
        return;
      }

      if (path === replayCollection && request.method() === "POST") {
        const body = request.postDataJSON() as { encounter_id?: string };
        expect(body.encounter_id).toBe(ENCOUNTER_ID);
        createCount += 1;
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify(replay)
        });
        return;
      }

      if (path === replayCollection + "/" + REPLAY_ID && request.method() === "GET") {
        reopenCount += 1;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(replay)
        });
        return;
      }

      if (path === replayCollection + "/" + REPLAY_ID + "/compare-current" && request.method() === "POST") {
        savedComparisonPayload = {
          comparison_version: "northstar.synthetic-context-replay-comparison.v1",
          scope: "synthetic_nonclinical_context_change_comparison",
          synthetic_only: true,
          patient_id: PATIENT_ID,
          encounter_id: ENCOUNTER_ID,
          baseline: {
            replay_id: REPLAY_ID,
            snapshot_sha256: replay.snapshot_sha256,
            captured_at: replay.created_at
          },
          current: { snapshot_sha256: "f".repeat(64) },
          compared_at: "2026-12-11T16:30:00Z",
          counts: {
            baseline_records: 3,
            current_records: 3,
            added: 0,
            changed: 1,
            missing: 0,
            ambiguous: 0,
            unchanged: 2
          },
          changes: [{
            status: "changed",
            identity: {
              resource_type: "Observation",
              source_system: "synthetic-replay-fixture",
              source_record_id_external: "external-observation-1"
            },
            baseline: {
              resource_type: "Observation",
              source_system: "synthetic-replay-fixture",
              source_record_id_external: "external-observation-1",
              source_version_id: "v1",
              source_payload_sha256: "c".repeat(64),
              record_sha256: "a".repeat(64),
              effective_time: "2026-12-01T09:10:00Z",
              source_last_updated_at: null,
              received_at: "2026-12-01T09:10:01Z",
              transform_version: "m12-test",
              import_batch_id: "batch-replay-1"
            },
            current: {
              resource_type: "Observation",
              source_system: "synthetic-replay-fixture",
              source_record_id_external: "external-observation-1",
              source_version_id: "v2",
              source_payload_sha256: "d".repeat(64),
              record_sha256: "b".repeat(64),
              effective_time: "2026-12-01T09:10:00Z",
              source_last_updated_at: null,
              received_at: "2026-12-11T16:30:00Z",
              transform_version: "m12-test",
              import_batch_id: "batch-replay-2"
            }
          }],
          clinical_input_mapping: {
            status: "not_approved",
            version: null,
            clinical_draft_generation_enabled: false,
            reason_code: "clinician_input_mapping_not_approved"
          },
          clinical_draft_generation_enabled: false,
          interpretation: "none_nonclinical_record_comparison_only",
          comparison_id: COMPARISON_ID,
          comparison_sha256: "1".repeat(64),
          audit_event_hash: "2".repeat(64),
          audit_event_previous_hash: "3".repeat(64),
          integrity_status: "recorded"
        };
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify(savedComparisonPayload)
        });
        return;
      }

      if (
        path === replayCollection + "/" + REPLAY_ID + "/comparisons"
        && request.method() === "GET"
      ) {
        const items = savedComparisonPayload ? [{
          comparison_id: COMPARISON_ID,
          comparison_sha256: "1".repeat(64),
          audit_event_hash: "2".repeat(64),
          audit_event_previous_hash: "3".repeat(64),
          compared_at: "2026-12-11T16:30:00Z",
          counts: {
            baseline_records: 3,
            current_records: 3,
            added: 0,
            changed: 1,
            missing: 0,
            ambiguous: 0,
            unchanged: 2
          },
          integrity_status: "verified"
        }] : [];
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ synthetic_only: true, items })
        });
        return;
      }

      if (
        path === replayCollection + "/" + REPLAY_ID + "/comparisons/" + COMPARISON_ID
        && request.method() === "GET"
        && savedComparisonPayload
      ) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ ...savedComparisonPayload, integrity_status: "verified" })
        });
        return;
      }

      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Not found" })
      });
    });

    await page.goto("/");
    await signInToApi(page);
    await navigateToPatients(page);

    const explorer = page.getByRole("region", { name: "Multi-patient synthetic context explorer" });
    await expect(explorer).toBeVisible();
    await expect(explorer.getByText("1 authorized patient(s)")).toBeVisible();

    await expect(explorer.getByLabel("Select encounter")).toHaveValue(ENCOUNTER_ID);
    await explorer.getByRole("button", { name: "Capture context replay" }).click();

    await expect(explorer.getByText("Stored context replay")).toBeVisible();
    await expect(explorer.getByText("Integrity verified")).toBeVisible();
    await expect(explorer.getByText(/synthetic context capture only/i)).toBeVisible();
    const envelope = explorer.getByRole("region", { name: "Patient-specific decision replay envelope" });
    await expect(envelope.getByText("AI decision not linked")).toBeVisible();
    await expect(envelope.getByText("No patient-specific AI decision is linked.")).toBeVisible();
    await expect(envelope.getByText("SYNTH-CASE-001")).toBeVisible();
    await expect(envelope.getByText("Source record references: 2")).toBeVisible();
    await expect(envelope.getByText("Data-quality flags: 0")).toBeVisible();

    await explorer.getByRole("button", { name: "Reopen" }).click();
    await expect(explorer.getByText("Stored context replay")).toBeVisible();
    await expect(explorer.getByRole("region", { name: "Patient-specific decision replay envelope" })).toBeVisible();
    await explorer.getByRole("button", { name: "Compare with current context" }).click();
    const comparison = explorer.getByRole("region", { name: "Synthetic context comparison" });
    await expect(comparison.getByText("Current stored context comparison")).toBeVisible();
    await expect(comparison.getByText("Observation · synthetic-replay-fixture · external-observation-1")).toBeVisible();
    await expect(comparison.getByText("changed", { exact: true })).toBeVisible();
    await expect(comparison.getByText(/Mapping not approved/)).toBeVisible();
    await expect(comparison.getByText("Saved payload SHA-256 recorded")).toBeVisible();
    await expect(comparison.getByText(/Saved comparison ID:/)).toBeVisible();
    await explorer.getByRole("button", { name: "Verify saved comparison" }).click();
    await expect(comparison.getByText("Saved payload SHA-256 verified")).toBeVisible();

    // Reopen the replay after the original comparison session and load its saved history.
    await explorer.getByRole("button", { name: "Reopen" }).click();
    const history = explorer.getByRole("region", { name: "Saved context comparison history" });
    await expect(history.getByText("Saved comparison history")).toBeVisible();
    await expect(history.getByText("verified", { exact: true })).toBeVisible();
    await history.getByRole("button", { name: "Open saved comparison" }).click();
    await expect(comparison.getByText("Saved payload SHA-256 verified")).toBeVisible();

    expect(createCount).toBe(1);
    expect(reopenCount).toBe(2);
  });
});
