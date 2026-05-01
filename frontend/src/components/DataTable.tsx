import type { ReactNode } from "react";

type Column<T> = {
  key: string;
  label: string;
  render: (row: T) => ReactNode;
};

type DataTableProps<T> = {
  title: string;
  rows: T[];
  columns: Array<Column<T>>;
  actions?: ReactNode;
};

export function DataTable<T>({ title, rows, columns, actions }: DataTableProps<T>) {
  // Tabla genérica usada por todas las pestañas para no repetir markup base.
  return (
    <article className="card table-card full-span">
      <div className="card-heading">
        <h2>{title}</h2>
      </div>
      {actions ? <div className="table-toolbar">{actions}</div> : null}
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              {columns.map((column) => (
                <th key={column.key}>{column.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={columns.length}>Sin datos disponibles</td>
              </tr>
            ) : (
              rows.map((row, index) => (
                <tr key={index}>
                  {columns.map((column) => (
                    <td key={column.key}>{column.render(row)}</td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </article>
  );
}
