export interface FormatReportOptions {
  content: string;
  title?: string;
  format?: "markdown" | "json";
}

export function formatReport(options: FormatReportOptions): string {
  const { content, title, format = "markdown" } = options;
  if (format === "json") {
    return JSON.stringify(
      {
        title: title || "Report",
        generatedAt: new Date().toISOString(),
        content,
      },
      null,
      2
    );
  }
  return title ? `# ${title}\n\n${content}` : content;
}