/* Current-run files are path inputs. publishDir is only an output sink. */
process REPORT {
    cache 'deep'
    tag 'report'
    label 'process_single'
    conda "${moduleDir}/../../envs/r_analysis.yml"
    container 'plasmidsolver-r-analysis:latest'
    publishDir "${params.outdir}/report", mode: params.publish_dir_mode

    input:
    tuple val(records), path(report_files, stageAs: 'inputs????/*')
    path samplesheet, stageAs: 'run_samplesheet.tsv'
    path report_template, stageAs: 'report_template.Rmd'
    path reporter, stageAs: 'generate_report.R'
    path plot_assets, stageAs: 'figure_sources/*'
    val settings

    output:
    path 'report.md', emit: report_md
    path 'report.html', emit: report_html
    path 'methods.md', emit: methods_md
    path 'report_data.json', emit: data_json
    path 'report_inputs.json', emit: inputs_json
    path 'figures', optional: true, emit: figures
    path 'REPORT.task_command.sh', emit: task_command

    script:
    def paths = report_files instanceof List ? report_files : [report_files]
    def manifest = [schema_version: 1, settings: settings, records: records.collect { record ->
        record.findAll { key, _value -> key != 'file_indices' } +
            [files: (record.file_indices ?: []).collect { index -> paths[index].toString() }]
    }]
    def json = groovy.json.JsonOutput.prettyPrint(groovy.json.JsonOutput.toJson(manifest))
    def plotCommand = settings.get('report_plots', true) ? '''
mkdir figure_code
cp -L figure_sources/* figure_code/
export MPLCONFIGDIR="$PWD/.mplconfig" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -B figure_code/plot_report.py --report-data report_data.json --manifest report_inputs.json --html report.html --output figures
echo >> report.md
echo '[Statistical figures and downloads](figures/index.html)' >> report.md
''' : ''
    """
cp -- "\${BASH_SOURCE[0]}" REPORT.task_command.sh
cat > report_inputs.json <<'PLASMIDSOLVER_REPORT_INPUTS_JSON'
${json}
PLASMIDSOLVER_REPORT_INPUTS_JSON
Rscript ${reporter} \\
    --manifest report_inputs.json --samplesheet ${samplesheet} \\
    --template ${report_template} --out-prefix .
${plotCommand}
    """
}

workflow REPORTING {
    take:
    ch_events
    samplesheet
    settings

    main:
    ch_inputs = ch_events.toList().map { entries ->
        entries = entries.sort { a, b ->
            groovy.json.JsonOutput.toJson(a[0]) <=> groovy.json.JsonOutput.toJson(b[0]) ?:
                a[1].collect { path -> path.toString() }.join('\n') <=> b[1].collect { path -> path.toString() }.join('\n')
        }
        def files = []
        def records = entries.collect { descriptor, sources ->
            if (!(descriptor instanceof Map)) error 'Invalid untyped report event'
            def indices = sources.collect { source ->
                files.add(source)
                files.size() - 1
            }
            descriptor + [file_indices: indices]
        }
        tuple(records, files)
    }
    plot_assets = ['bin/plot_report.py', 'bin/plot_table.py', 'assets/plasmidsolver.mplstyle'].collect { asset ->
        file("${moduleDir}/../../${asset}", checkIfExists: true)
    }
    REPORT(ch_inputs, samplesheet, file("${moduleDir}/../../assets/plasmid_report.Rmd"),
           file("${moduleDir}/../../bin/generate_report.R"), plot_assets, settings)

    emit:
    data_json = REPORT.out.data_json
    inputs_json = REPORT.out.inputs_json
    report_md = REPORT.out.report_md
    report_html = REPORT.out.report_html
    methods_md = REPORT.out.methods_md
    figures = REPORT.out.figures
}
