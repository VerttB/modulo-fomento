export default function PanelHeader({ title, subtitle, action, onAction, children }) {
  return (
    <div className="panel-header">
      <div><h3>{title}</h3><p>{subtitle}</p></div>
      <div className="panel-header-actions">
        {action && onAction ? (
          <button onClick={onAction} className="panel-action">{action}</button>
        ) : action ? (
          <span className="panel-action-label">{action}</span>
        ) : null}
        {children}
      </div>
    </div>
  );
}
