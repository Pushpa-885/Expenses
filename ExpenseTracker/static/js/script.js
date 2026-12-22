document.addEventListener("DOMContentLoaded", function () {
  const fromDate = document.getElementById("id_date_from");
  const toDate = document.getElementById("id_date_to");
  if (fromDate && toDate) {
    fromDate.addEventListener("change", function () {
      toDate.min = fromDate.value;
    });
    toDate.addEventListener("change", function () {
      fromDate.max = toDate.value;
    });
  }
});
