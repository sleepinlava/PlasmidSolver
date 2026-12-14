nextflow.enable.dsl=2

include { PLASMID_CONSENSUS } from '../../modules/detection/consensus'
include { PLASMID_STRUCTURE } from '../../modules/detection/structure'

workflow {
    inputs = Channel.fromList(params.ids.split(',').toList()).map { sid ->
        def base = "${params.fixture_dir}/${sid}"
        def extras = ['plasme.tsv', 'plasx.tsv', 'platon.tsv', 'scapp.fasta']
            .collect { suffix -> file("${base}.${suffix}") }
            .findAll { candidate -> candidate.exists() }
        tuple([id: sid], file("${base}.assembly.fa", checkIfExists: true),
              file("${base}.genomad.tsv", checkIfExists: true), extras)
    }
    PLASMID_CONSENSUS(inputs)
    PLASMID_STRUCTURE(PLASMID_CONSENSUS.out.contigs)
}
