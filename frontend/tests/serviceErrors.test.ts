import { describe, expect, it } from "vitest";
import { ApiError } from "../src/api";
import { serviceErrorMessage } from "../src/serviceErrors";

describe("service error recovery", () => {
  it("keeps raw server details out of outages for ordinary users", () => {
    const error = new ApiError(503, "Database unavailable or migrations pending at private-host");
    const message = serviceErrorMessage(error, false);
    expect(message).toContain("database is temporarily unavailable");
    expect(message).not.toContain("private-host");
    expect(message).not.toContain("scripts/doctor.py");
    expect(serviceErrorMessage(error, true)).toContain("scripts/doctor.py");
  });

  it("explains unavailable optional capabilities without exposing credentials", () => {
    expect(serviceErrorMessage(new ApiError(503, "Vector operations require PostgreSQL"), false))
      .toContain("Keyword search remains available");
    expect(serviceErrorMessage(new ApiError(503, "Job broker unavailable"), false))
      .toContain("Background processing is unavailable");
    expect(serviceErrorMessage(new ApiError(503, "Provider credentials missing: secret"), false))
      .not.toContain("secret");
  });

  it("preserves actionable validation errors and explains lost connections", () => {
    expect(serviceErrorMessage(new ApiError(422, "Choose a project"), false)).toBe("Choose a project");
    expect(serviceErrorMessage(new TypeError("Failed to fetch"), false)).toContain("Cannot reach");
  });

  it("retains short public 503 details while rejecting internal paths", () => {
    expect(serviceErrorMessage(new ApiError(503, "Synthetic save failure"), false))
      .toBe("Synthetic save failure");
    expect(serviceErrorMessage(new ApiError(503, "Traceback at /private/file"), false))
      .not.toContain("/private/file");
  });
});
