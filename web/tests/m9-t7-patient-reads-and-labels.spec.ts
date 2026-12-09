import { expect, Page, test } from "@playwright/test";

const MOCK_API_BASE = "http://127.0.0.1:8000";
const LIVE_PATIENT_ID = "11111111-1111-4111-8111-111111111111";

async function signInToApi(page: Page) {
  await page.getByRole("button", { name: /Sign in to API/i }).click();
  await page.locator("#session-tenant").fill("tenant-t7");
  await page.locator("#session-token").fill("token-t7");
  await page.getByRole("button", { name: /Use for this session/i }).click();
  await expect(page.getByRole("button", { name: /Sign out · tenant tenant-t7/i })).toBeVisible();
}

async function navigateInApp(page: Page, linkName: string) {
  const width = page.viewportSize()?.width ?? 1440;
  if (width <= 820) {
    const openNav = page.getByRole("button", { name: "Open navigation" });
    await openNav.waitFor({ state: "visible" });
    await openNav.focus();
    await page.keyboard.press("Enter");
    await page.locator("aside.sidebar.sidebar-open").waitFor({ state: "visible" });
  }
  await page.locator("aside.sidebar").getByRole("link", { name: linkName, exact: true }).click();
}

function buildLivePatientPayload() {
  return {
    patient_id: LIVE_PATIENT_ID,
    source_system: "live-fhir-r4",
    synthetic: true,
    resource_data: {
      resourceType: "Patient",
      id: LIVE_PATIENT_ID,
      name: [{ given: ["Amira"], family: "Hassan" }],
      gender: "female",
      birthDate: "1974-05-10",
      managingOrganization: { display: "Northstar Live Clinic" }
    },
    provenance: {
      source_system: "live-fhir-r4",
      source_record_id: "src-pat-001",
      source_resource_type: "Patient",
      source_record_id_external: "ext-pat-001",
      source_version_id: "3",
      source_last_updated_at: "2026-04-01T08:00:00Z",
      source_recorded_at: "2026-04-01T08:00:00Z",
      effective_time: "2026-04-01T08:00:00Z",
      received_at: "2026-04-01T08:01:00Z",
      payload_sha256: "a".repeat(64),
      transform_version: "m5.1",
      import_batch_id: "batch-live-01"
    },
    data_quality: []
  };
}

function buildLiveTimelinePayload() {
  return {
    patient_id: LIVE_PATIENT_ID,
    items: [
      {
        resource_type: "Observation",
        resource_id: "obs-live-1",
        effective_time: "2026-04-02T09:15:00Z",
        source_record_id: "src-obs-1",
        provenance: {
          source_system: "live-fhir-r4",
          resource_type: "Observation",
          source_record_id: "src-obs-1",
          source_record_id_external: "ext-obs-1",
          source_version_id: "1",
          source_last_updated_at: "2026-04-02T09:15:00Z",
          source_recorded_at: "2026-04-02T09:15:00Z",
          effective_time: "2026-04-02T09:15:00Z",
          received_at: "2026-04-02T09:16:00Z",
          payload_sha256: "b".repeat(64),
          transform_version: "m5.1",
          import_batch_id: "batch-live-01"
        },
        resource_data: {
          code: { text: "HbA1c" },
          valueQuantity: { value: 7.1, unit: "%" }
        }
      },
      {
        resource_type: "Condition",
        resource_id: "cond-live-1",
        effective_time: "2026-03-10T10:00:00Z",
        source_record_id: "src-cond-1",
        provenance: null,
        resource_data: {
          code: { text: "Stage 2 hypertension" }
        }
      }
    ]
  };
}

test.describe("T7 Patient & Timeline Live Reads and Synthetic Fixture Labels", () => {
  test("signed-out patient and fixture-only screens show visible Synthetic fixture label", async ({ page }) => {
    for (const route of [
      "/patients",
      "/patients/SYNTH-P-1042",
      "/encounters",
      "/review-queue",
      "/integrations",
      "/evaluation",
      "/administration"
    ]) {
      await page.goto(route);
      await expect(page.getByText("Synthetic fixture").first()).toBeVisible();
    }
  });

  test("signed-in lookup and patient profile read live patient-context endpoints with auth headers", async ({ page }) => {
    const headersByPath = new Map<string, { auth: string | null; tenant: string | null }>();

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(`${MOCK_API_BASE}/**`, async (route) => {
      const req = route.request();
      const path = new URL(req.url()).pathname;
      const hdrs = req.headers();
      if (path.startsWith("/api/v1/")) {
        headersByPath.set(path, {
          auth: hdrs["authorization"] ?? null,
          tenant: hdrs["x-tenant-id"] ?? null
        });
      }

      if (path === "/health/live" || path === "/health/ready") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
        return;
      }
      if (path === "/api/v1/ai/status") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ enabled: true, available: false, provider: "ollama", model_configured: true, reason_code: null })
        });
        return;
      }
      if (path === `/api/v1/patient-context/patients/${LIVE_PATIENT_ID}`) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLivePatientPayload())
        });
        return;
      }
      if (path === `/api/v1/patient-context/patients/${LIVE_PATIENT_ID}/timeline`) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLiveTimelinePayload())
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await navigateInApp(page, "Patients");
    await expect(page.getByRole("heading", { level: 1, name: "Patients" })).toBeVisible({ timeout: 15000 });

    await page.locator("#live-patient-lookup").fill(LIVE_PATIENT_ID);
    await page.getByRole("button", { name: "Lookup live patient" }).click();
    await expect(page.getByText(`Authorized patient loaded · ${LIVE_PATIENT_ID}`)).toBeVisible();

    await page.getByRole("link", { name: /Open live profile & timeline/i }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Amira Hassan" })).toBeVisible({ timeout: 15000 });

    await expect(page.getByText("Live API", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Stage 2 hypertension", { exact: true })).toBeVisible();
    await expect(page.getByRole("cell", { name: "HbA1c" })).toBeVisible();
    await expect(page.getByText("Observation: HbA1c")).toBeVisible();
    await expect(page.getByText("Mira Chen")).toHaveCount(0);

    expect(headersByPath.get(`/api/v1/patient-context/patients/${LIVE_PATIENT_ID}`)).toEqual({
      auth: "Bearer token-t7",
      tenant: "tenant-t7"
    });
    expect(headersByPath.get(`/api/v1/patient-context/patients/${LIVE_PATIENT_ID}/timeline`)).toEqual({
      auth: "Bearer token-t7",
      tenant: "tenant-t7"
    });
  });

  test("signed-in patient and timeline errors show inline alert with Retry and hide fixtures", async ({ page }) => {
    let failLookup = true;
    let failTimeline = true;

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(`${MOCK_API_BASE}/**`, async (route) => {
      const path = new URL(route.request().url()).pathname;

      if (path === "/health/live" || path === "/health/ready") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
        return;
      }
      if (path === "/api/v1/ai/status") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ enabled: true, available: false, provider: "ollama", model_configured: true, reason_code: null })
        });
        return;
      }
      if (path === `/api/v1/patient-context/patients/${LIVE_PATIENT_ID}`) {
        if (failLookup) {
          await route.fulfill({
            status: 500,
            contentType: "application/json",
            body: JSON.stringify({ detail: "Patient grant lookup failed" })
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLivePatientPayload())
        });
        return;
      }
      if (path === `/api/v1/patient-context/patients/${LIVE_PATIENT_ID}/timeline`) {
        if (failTimeline) {
          await route.fulfill({
            status: 500,
            contentType: "application/json",
            body: JSON.stringify({ detail: "Timeline query failed" })
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLiveTimelinePayload())
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await navigateInApp(page, "Patients");
    await expect(page.getByRole("heading", { level: 1, name: "Patients" })).toBeVisible({ timeout: 15000 });

    await page.locator("#live-patient-lookup").fill(LIVE_PATIENT_ID);
    await page.getByRole("button", { name: "Lookup live patient" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Patient grant lookup failed" })).toBeVisible();

    failLookup = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText(`Authorized patient loaded · ${LIVE_PATIENT_ID}`)).toBeVisible();

    await page.getByRole("link", { name: /Open live profile & timeline/i }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Timeline query failed" })).toBeVisible({ timeout: 15000 });
    await expect(page.getByText("Mira Chen")).toHaveCount(0);

    failTimeline = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Amira Hassan" })).toBeVisible();
    await expect(page.getByText("Observation: HbA1c")).toBeVisible();
  });
});
