// ========================================
// FileUpload runtime policy tests
// ========================================

import { render, screen, waitFor } from "@testing-library/react";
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
});
