nextflow.enable.dsl = 2

/*
 * PRJNA664754 队列级收尾分析（在 31 个批次全部完成后运行）：
 * 从各批次已发布的结果收集 megahit 组装、共识质粒序列、去宿主 reads，
 * 构建 cohort 级共享参考并重新定量（SHARED_QUANTIFICATION），
 * 然后跑跨样本统计（CROSS_SAMPLE）：diversity / 内部差异分析 / DESeq2 / FastSpar 网络。
 * 放在流程项目目录内，nextflow.config 与 conf/*.config 会自动加载。
 */

include { SHARED_QUANTIFICATION } from './subworkflows/shared_quantification'
include { CROSS_SAMPLE } from './subworkflows/cross_sample'
include { reportSamples } from './lib/report_events'

def scanCohortResults(rootDir, batchPattern) {
    def root = file(rootDir)
    def batches = root.listFiles().findAll { d -> java.nio.file.Files.isDirectory(d) && (d.name ==~ batchPattern) }.sort { it.name }
    def byId = [:].withDefault { [:] }
    batches.each { bd ->
        file("${bd}/02_assembly/megahit").listFiles()?.each { f ->
            def m = (f.name =~ /^(.+)\.megahit\.contigs\.fa\.gz$/)
            if (m.find()) {
                if (byId[m.group(1)].assembly) error "cohort_wrapup: duplicate assembly for sample ${m.group(1)} across batches"
                byId[m.group(1)].assembly = f
            }
        }
        file("${bd}/04_plasmid_detection/consensus").listFiles()?.each { f ->
            def pm = (f.name =~ /^(.+)\.plasmid_contigs\.fasta$/)
            if (pm.find()) byId[pm.group(1)].plasmid = f
            def cm = (f.name =~ /^(.+)\.plasmid_consensus\.tsv$/)
            if (cm.find()) byId[cm.group(1)].consensus = f
        }
        file("${bd}/04_plasmid_detection/structure").listFiles()?.each { f ->
            def m = (f.name =~ /^(.+)\.plasmid_structure\.tsv$/)
            if (m.find()) byId[m.group(1)].structure = f
        }
        file("${bd}/01_qc/host_removal/bowtie2").listFiles()?.each { f ->
            def m = (f.name =~ /^(.+)\.host\.unmapped_([12])\.fastq\.gz$/)
            if (m.find()) {
                if (m.group(2) == '1') byId[m.group(1)].r1 = f
                else byId[m.group(1)].r2 = f
            }
        }
    }
    return byId
}

workflow {
    def rows = file(params.samplesheet).splitCsv(header: true, sep: '\t')
    if (rows.isEmpty()) error "cohort_wrapup: samplesheet has no data rows"
    def found = scanCohortResults(params.results_root, params.batch_pattern ?: '(az|cp|ca|lv)\\d{2}')
    def staging = file("${params.outdir}/_staging")
    staging.mkdirs()

    def asmCh = []
    def plsCh = []
    def readCh = []
    def fastaRows = []
    def consensusRows = []
    def structureRows = []
    def skipped = []
    rows.each { row ->
        def id = row.sample_id
        def e = found[id]
        // 零质粒样本允许 plasmid_contigs.fasta 为空，其余产物必须齐全
        if (!e || !e.assembly || !e.r1 || !e.r2 || !e.consensus || !e.structure) {
            skipped << id
            return
        }
        def meta = [id: id, single_end: false]
        asmCh << tuple(meta, e.assembly)
        def pl = e.plasmid
        if (!pl || pl.size() == 0) {
            // 与主流水线一致：零质粒样本以空 fasta 进入共享目录构建
            def empty = file("${staging}/${id}.empty.fasta")
            if (!empty.exists()) empty.text = ''
            pl = empty
        }
        plsCh << tuple(meta, pl)
        readCh << tuple(meta, e.r1, e.r2)
        fastaRows << tuple(meta, pl)
        consensusRows << tuple(meta, e.consensus)
        structureRows << tuple(meta, e.structure)
    }
    if (skipped) {
        error "cohort_wrapup: 输入不全的样本 (${skipped.size()}/${rows.size()})，请先补齐批次产物再运行: ${skipped.join(',')}"
    }
    def n_samples = asmCh.size()
    def n_groups = rows.collect { it.group ?: '' }.unique().size()
    log.info "cohort_wrapup: ${n_samples} samples, ${n_groups} groups"

    SHARED_QUANTIFICATION(Channel.fromList(asmCh), Channel.fromList(plsCh),
                          Channel.fromList(readCh), Channel.empty(), 'short', n_samples)

    def ch_plasmids = Channel.fromList(plsCh).filter { meta, f -> f.size() > 0 }
    // 与主流水线一致：向 CROSS_SAMPLE 传入逐样本质粒报告事件及共享定量溯源，
    // 否则最终 REPORT 会因缺少 plasmid_fasta/consensus/structure 输入而失败。
    def ch_done = SHARED_QUANTIFICATION.out.report_events.mix(
        reportSamples(Channel.fromList(fastaRows), 'plasmid_fasta', 'PLASMID_CONSENSUS'),
        reportSamples(Channel.fromList(consensusRows), 'consensus', 'PLASMID_CONSENSUS'),
        reportSamples(Channel.fromList(structureRows), 'structure', 'PLASMID_STRUCTURE')
    )
    CROSS_SAMPLE(SHARED_QUANTIFICATION.out.contigs, SHARED_QUANTIFICATION.out.plasmids,
                 SHARED_QUANTIFICATION.out.states, ch_plasmids, ch_done,
                 n_samples, n_groups)
}
