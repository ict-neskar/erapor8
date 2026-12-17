<?php
// Pembantu uji: ubah sel berkas xlsx seperti yang dilakukan pengisi, atau cetak isinya.
// php ubah_xlsx.php baca <berkas>
// php ubah_xlsx.php ubah <asal> <hasil>   (JSON di stdin: {"sel": {"D2": 3, "E2": "x"}, "judul": "..."})
require getcwd().'/vendor/autoload.php';
use PhpOffice\PhpSpreadsheet\Cell\DataType;
use PhpOffice\PhpSpreadsheet\IOFactory;

$buku = IOFactory::load($argv[2]);
$sheet = $buku->getSheet(0);
if ($argv[1] === 'baca') {
    $sel = [];
    foreach ($sheet->getCoordinates() as $k) {
        $c = $sheet->getCell($k);
        $sel[$k] = [$c->getValue(), $c->getDataType(), $c->getStyle()->getNumberFormat()->getFormatCode(), $c->getStyle()->getProtection()->getLocked()];
    }
    echo json_encode(['judul' => $sheet->getTitle(), 'proteksi' => (bool) $sheet->getProtection()->getSheet(), 'sel' => $sel]);
    exit;
}
$isi = json_decode(stream_get_contents(STDIN), true);
foreach ($isi['sel'] ?? [] as $k => $v) {
    if ($v === null) {
        $sheet->setCellValueExplicit($k, null, DataType::TYPE_NULL);
    } elseif (is_string($v) && !str_starts_with($v, '=')) {
        $sheet->setCellValueExplicit($k, $v, DataType::TYPE_STRING);
    } else {
        $sheet->setCellValue($k, $v);
    }
}
if (isset($isi['judul'])) {
    $sheet->setTitle($isi['judul']);
}
IOFactory::createWriter($buku, 'Xlsx')->save($argv[3]);
