// ========================================
// FileUpload runtime policy tests
// ========================================

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { FileUpload } from "@/components/FileUpload";
import { getFileUploadPolicy } from "@/lib/api";
import type { FileUploadPolicy } from "@/types";

// Keep network behavior deterministic while exercising the real component state flow.
jest.mock("@/lib/api", () => ({
  getFileUploadPolicy: jest.fn(),
  uploadFile: jest.fn(),
  uploadFilesBatch: jest.fn(),
}));

const mockedGetFileUploadPolicy = getFileUploadPolicy as jest.MockedFunction<
  typeof getFileUploadPolicy
>;

// Build a controllable promise for the loading-state assertion.
function createDeferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((promiseResolve, promiseReject) => {
    resolve = promiseResolve;
    reject = promiseReject;
  });

  return { promise, reject, resolve };
}

const uploadPolicy: FileUploadPolicy = {
  allowed_extensions: [".md", ".txt"],
  max_file_size_mb: 7,
};

describe("FileUpload runtime policy", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("disables selection while the backend policy is loading", () => {
    const deferredPolicy = createDeferred<FileUploadPolicy>();
    mockedGetFileUploadPolicy.mockReturnValueOnce(deferredPolicy.promise);

    const { container } = render(<FileUpload projectId="project-1" />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;

    expect(input).toBeDisabled();
    expect(screen.getByText("正在加载上传规则...")).toBeInTheDocument();
  });

  it("uses the resolved backend policy for accept and the upload hint", async () => {
    mockedGetFileUploadPolicy.mockResolvedValueOnce(uploadPolicy);

    const { container } = render(<FileUpload projectId="project-1" />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;

    await waitFor(() => {
      expect(input).toBeEnabled();
    });

    expect(input).toHaveAttribute("accept", ".md,.txt");
    expect(container).toHaveTextContent("支持格式: .md, .txt");
    expect(container).toHaveTextContent("单个文件大小上限: 7 MB");
  });

  it("keeps selection disabled and shows the policy error after rejection", async () => {
    mockedGetFileUploadPolicy.mockRejectedValueOnce(new Error("policy unavailable"));

    const { container } = render(<FileUpload projectId="project-1" />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;

    await waitFor(() => {
      expect(screen.getByText("上传规则不可用，请刷新页面后重试。")).toBeInTheDocument();
    });

    expect(input).toBeDisabled();
    expect(
      screen.getByText("无法加载上传规则：policy unavailable。请刷新页面后重试。")
    ).toBeInTheDocument();
  });

  it("rejects files larger than the resolved backend policy limit", async () => {
    mockedGetFileUploadPolicy.mockResolvedValueOnce(uploadPolicy);

    const { container } = render(<FileUpload projectId="project-1" />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    const oversizedFile = new File(["x"], "large.md", { type: "text/markdown" });
    Object.defineProperty(oversizedFile, "size", {
      value: uploadPolicy.max_file_size_mb * 1024 * 1024 + 1,
    });

    await waitFor(() => {
      expect(input).toBeEnabled();
    });

    fireEvent.change(input, { target: { files: [oversizedFile] } });

    expect(
      screen.getByText("文件大小超过限制: large.md。单个文件最大允许: 7 MB")
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "上传文件 (1)" })).not.toBeInTheDocument();
  });
});
