/* Reporting records describe outputs from this execution, never publishDir.
 * Files for counts, command provenance and explicitly selected numeric plots
 * are staged. Other outputs remain evidence only.
 */
def reportValue(value) {
    if (value instanceof Map) return value.collectEntries { k, v -> [(k.toString()): reportValue(v)] }
    if (value instanceof Collection) return value.collect { reportValue(it) }
    if (value == null || value instanceof Number || value instanceof Boolean) return value
    return value.toString()
}

def reportEvidence(recordedOutputs, section, producer) {
    def outputs = recordedOutputs.channels
    def streams = outputs.getNames().collect { outputName ->
        if (outputName == 'cohort_provenance') {
            return outputs.getProperty(outputName).map { process, command, probe, stdout, checksum, cohort_csv ->
                def members = cohort_csv.toString().trim() ? cohort_csv.toString().trim().split(',') as List : []
                tuple([section: section, producer: producer, kind: 'runtime_command', cohort: true,
                       task_process: process.toString(),
                       sample_id: 'cohort:' + process.toString(),
                       analysis_sample_id: 'cohort:' + process.toString(),
                       cohort_samples: members,
                       script_sha256: checksum.toString().tokenize()[0],
                       runtime_probe: [command: probe.toString(), stdout: stdout.toString()]], [command])
            }
        }
        if (outputName == 'task_provenance') {
            return outputs.getProperty(outputName).map { process, meta, command, probe, stdout, checksum ->
                def is_cohort = meta.cohort == true
                def original = meta.gplas_original_meta ?: meta
                def record = [section: section, producer: producer, kind: 'runtime_command',
                              task_process: process.toString(),
                              script_sha256: checksum.toString().tokenize()[0],
                              runtime_probe: [command: probe.toString(), stdout: stdout.toString()]]
                if (is_cohort) {
                    def members = meta.cohort_samples
                    record['sample_id'] = 'cohort:' + process.toString()
                    record['analysis_sample_id'] = 'cohort:' + process.toString()
                    record['cohort'] = true
                    record['cohort_samples'] = members instanceof Collection ? members.collect { it.toString() } : []
                } else {
                    record['sample_id'] = original.id.toString()
                    record['analysis_sample_id'] = meta.id.toString()
                }
                tuple(record, [command])
            }
        }
        def forPlot = (recordedOutputs.plot ?: []).contains(outputName)
        outputs.getProperty(outputName).map { value ->
            tuple([section: section, producer: producer, kind: 'evidence', output: outputName,
                   evidence: reportValue(value)], forPlot ? [value] : [])
        }
    }
    return streams.inject(Channel.empty()) { merged, stream -> merged.mix(stream) }
}

def reportSamples(channel, kind, producer) {
    return channel.map { meta, source ->
        tuple([section: '04_plasmid_detection', producer: producer, kind: kind,
               sample_id: meta.id.toString()], [source])
    }
}

def reportSettings(params) {
    def keys = ['platform', 'project_name', 'report_plots', 'short_read_assembler', 'hybrid_assembler',
                'consensus_method', 'consensus_weights', 'plasmid_detection_tools',
                'tier_c_short', 'tier_c_long',
                'plasmid_binning_tools', 'typing_tools', 'typing_optional_tools',
                'annotation_tools', 'annotation_optional_tools', 'host_prediction_tools',
                'mag_tools', 'comparative_tools', 'comparative_optional_tools',
                'host_plasmid_linking', 'host_linking_methods', 'host_linking_optional_methods',
                'run_fastqc', 'run_multiqc', 'run_diversity', 'run_differential_internal',
                'run_differential_deseq2', 'run_network']
    return keys.findAll { params.containsKey(it) }.collectEntries { key -> [(key): reportValue(params[key])] }
}
