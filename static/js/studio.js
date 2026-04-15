function studioPage() {
  return {
    selectedLabel: "Aucun bloc sélectionné",
    selectBlock(element) {
      document.querySelectorAll("[data-block]").forEach((node) => node.classList.remove("is-selected"));
      element.classList.add("is-selected");
      this.selectedLabel = element.dataset.label || "Bloc";
    },
  };
}

document.addEventListener("DOMContentLoaded", () => {
  const layoutRoot = document.querySelector("[data-layout-root]");
  const layoutInput = document.querySelector("[data-layout-input]");

  const updateLayoutPayload = () => {
    if (!layoutRoot || !layoutInput) {
      return;
    }

    const rect = layoutRoot.getBoundingClientRect();
    const mmPerPxX = 210 / rect.width;
    const mmPerPxY = 297 / rect.height;
    const payload = {};

    document.querySelectorAll("[data-block]").forEach((block) => {
      const page = block.dataset.page;
      const blockId = block.dataset.blockId;
      payload[page] = payload[page] || {};
      payload[page][blockId] = {
        x: Number((block.offsetLeft * mmPerPxX).toFixed(2)),
        y: Number((block.offsetTop * mmPerPxY).toFixed(2)),
        w: Number((block.offsetWidth * mmPerPxX).toFixed(2)),
        h: Number((block.offsetHeight * mmPerPxY).toFixed(2)),
      };
    });

    layoutInput.value = JSON.stringify(payload);
  };

  if (!window.interact) {
    updateLayoutPayload();
    return;
  }

  window
    .interact("[data-block]")
    .draggable({
      listeners: {
        move(event) {
          const target = event.target;
          const startX = parseFloat(target.dataset.x || target.offsetLeft);
          const startY = parseFloat(target.dataset.y || target.offsetTop);
          const nextX = startX + event.dx;
          const nextY = startY + event.dy;

          target.style.left = `${nextX}px`;
          target.style.top = `${nextY}px`;
          target.dataset.x = nextX;
          target.dataset.y = nextY;
          updateLayoutPayload();
        },
      },
    })
    .resizable({
      edges: { left: true, right: true, bottom: true, top: true },
      listeners: {
        move(event) {
          const target = event.target;
          let x = parseFloat(target.dataset.x || target.offsetLeft);
          let y = parseFloat(target.dataset.y || target.offsetTop);

          target.style.width = `${event.rect.width}px`;
          target.style.height = `${event.rect.height}px`;

          x += event.deltaRect.left;
          y += event.deltaRect.top;

          target.style.left = `${x}px`;
          target.style.top = `${y}px`;
          target.dataset.x = x;
          target.dataset.y = y;
          updateLayoutPayload();
        },
      },
    });

  updateLayoutPayload();
});
