import { useEffect, useId, useState } from "react";

type ChartHeadingProps = {
  title: string;
  description: string;
};

export function ChartHeading({ title, description }: ChartHeadingProps) {
  const [open, setOpen] = useState(false);
  const modalTitleId = useId();

  useEffect(() => {
    if (!open) {
      return;
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div className="card-heading chart-heading">
      <h2>{title}</h2>
      <button
        className="chart-info-button"
        type="button"
        aria-label={`Información del gráfico: ${title}`}
        aria-expanded={open}
        onClick={() => setOpen(true)}
      >
        i
      </button>

      {open ? (
        <div className="chart-info-backdrop" role="presentation" onClick={() => setOpen(false)}>
          <section
            className="chart-info-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby={modalTitleId}
            onClick={(event) => event.stopPropagation()}
          >
            <div className="chart-info-modal-header">
              <h3 id={modalTitleId}>{title}</h3>
              <button className="dialog-close" type="button" onClick={() => setOpen(false)}>
                Cerrar
              </button>
            </div>
            <p>{description}</p>
          </section>
        </div>
      ) : null}
    </div>
  );
}
