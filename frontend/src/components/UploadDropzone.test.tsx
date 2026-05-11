import { describe, expect, it } from "vitest";

import {
  EXCEL_UPLOAD_ACCEPT,
  getXlsxUploadValidationError,
  XLSX_UPLOAD_ERROR_MESSAGE,
} from "./UploadDropzone";

describe("UploadDropzone Excel constraints", () => {
  it("configures the file input to accept only .xlsx files", () => {
    expect(EXCEL_UPLOAD_ACCEPT).toEqual({
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
    });
  });

  it("accepts .xlsx filenames case-insensitively", () => {
    expect(getXlsxUploadValidationError({ name: "plantilla.XLSX" } as File)).toBeNull();
  });

  it("returns a clear validation message for other formats", () => {
    expect(getXlsxUploadValidationError({ name: "plantilla.xls" } as File)).toEqual({
      code: "file-invalid-type",
      message: XLSX_UPLOAD_ERROR_MESSAGE,
    });
  });
});
