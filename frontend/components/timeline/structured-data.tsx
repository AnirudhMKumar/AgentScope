import type { StructuredValue } from "@/lib/api/contracts";

function Primitive({ value }: { value: string | number | boolean | null }) {
  if (value === null) return <span className="primitive">null</span>;
  return <span className="primitive">{typeof value === "string" ? value : String(value)}</span>;
}

export function StructuredData({ value }: { value: StructuredValue }) {
  if (value === null || typeof value !== "object") return <Primitive value={value} />;
  if (Array.isArray(value)) {
    if (!value.length) return <span className="primitive">[]</span>;
    return <ol className="nested">{value.map((item, index) => <li key={index}><StructuredData value={item} /></li>)}</ol>;
  }
  const entries = Object.entries(value);
  if (!entries.length) return <span className="primitive">{`{}`}</span>;
  return <dl className="kv nested">{entries.map(([key, item]) => <div key={key} style={{ display: "contents" }}><dt className="mono">{key}</dt><dd><StructuredData value={item} /></dd></div>)}</dl>;
}
