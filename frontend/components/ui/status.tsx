export function Status({ value }: { value: string }) {
  const safe = value.toLowerCase().replace(/[^a-z-]/g, "");
  return <span className={`status status-${safe}`}><span className="sr-only">Status: </span>{value}</span>;
}
