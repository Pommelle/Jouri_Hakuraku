export default function EvidenceCitationTag({
  id,
  active,
  onClick,
}: {
  id: string;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      className={`citation-tag ${active ? 'active' : ''}`}
      onClick={onClick}
      title={`查看引用证据 ${id}`}
    >
      <span className="citation-bracket">[</span>
      <code>{id}</code>
      <span className="citation-bracket">]</span>
    </button>
  );
}
