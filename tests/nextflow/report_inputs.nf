nextflow.enable.dsl=2
include { REPORTING } from '../../modules/cross_sample/report'
include { reportEvidence; reportSamples } from '../../lib/report_events'

process LATE_OPTIONAL {
    publishDir "${params.outdir}/08_annotation", enabled: false
    input:
    val fail_late
    output:
    path 'late.txt', emit: result
    tuple val('LATE_OPTIONAL'), val('controlled_delay'), val('not_a_biological_tool'), emit: versions_control
    script:
    """
    sleep 2
    ${fail_late ? 'echo deliberate-late-failure >&2; exit 7' : "printf 'declared current output\\n' > late.txt"}
    """
}

// Numerical summaries only. The unstaged output must remain evidence-only.
process NUMERIC_FIXTURE {
    output:
    path 'values.tsv', emit: plasmids
    path 'other.txt', emit: other
    script:
    """
    printf 'plasmid_id\tsample_id\tcoverage\nA\t001\t0\nA\tS.1\t2\nB\t001\t1\nB\tS.1\t0\n' > values.tsv
    echo unused > other.txt
    """
}

workflow {
    ids = ['S.1', '001']
    fasta = Channel.fromList(ids).map { sid -> tuple([id: sid], file("${params.fixture_dir}/${sid}/plasmids.fasta", checkIfExists: true)) }
    consensus = Channel.fromList(ids.reverse()).map { sid -> tuple([id: sid], file("${params.fixture_dir}/${sid}/consensus.tsv", checkIfExists: true)) }
    structure = Channel.fromList(ids).map { sid -> tuple([id: sid], file("${params.fixture_dir}/${sid}/structure.tsv", checkIfExists: true)) }
    events = reportSamples(fasta, 'plasmid_fasta', 'controlled_detection')
        .mix(reportSamples(consensus, 'consensus', 'controlled_detection'),
             reportSamples(structure, 'structure', 'controlled_structure'))
    if (params.run_late) {
        LATE_OPTIONAL(params.fail_late)
        events = events.mix(reportEvidence([channels: LATE_OPTIONAL.out], '08_annotation', 'LATE_OPTIONAL'))
    }
    def plots = params.containsKey('report_plots') ? params.report_plots : true
    if (params.containsKey('test_plot_tables') && params.test_plot_tables) {
        NUMERIC_FIXTURE()
        events = events.mix(reportEvidence([channels: NUMERIC_FIXTURE.out, plot: plots ? ['plasmids'] : []],
                                            '11_diversity', 'STATISTICS_INPUTS'))
    }
    REPORTING(events, file("${params.fixture_dir}/samples.tsv", checkIfExists: true),
              [platform: 'assembly', project_name: 'Explicit current inputs', report_plots: plots])
}
