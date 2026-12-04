export default function PanelHeader({ title, subtitle, action, onAction, children }) {
  return (
    <div className="panel-header">
      <div><h3>{title}</h3><p>{subtitle}</p></div>
      <div className="panel-header-actions">
        {action && <button onClick={onAction} className="panel-action">{action}</button>}
        {children}
      </div>
    </div>
  );
}
